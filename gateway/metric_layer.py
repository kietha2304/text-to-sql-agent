"""The metrics the agent may use, and their SQL, both from MetricFlow.

MetricFlow gets the metric definitions and writes SQL. It never sees the database: the SQL goes
through the gateway's checks like any other.
"""

import logging
import threading
from collections.abc import Collection
from dataclasses import dataclass, field
from typing import Any

import sqlglot
from metricflow.engine.metricflow_engine import MetricFlowEngine, MetricFlowQueryRequest
from metricflow.protocols.sql_client import SqlEngine
from metricflow.sql.render.clickhouse import ClickHouseSqlPlanRenderer
from metricflow_semantic_interfaces.implementations.semantic_manifest import (
    PydanticSemanticManifest,
)
from metricflow_semantic_interfaces.transformations.semantic_manifest_transformer import (
    PydanticSemanticManifestTransformer,
)
from metricflow_semantic_interfaces.type_enums import DimensionType, EntityType, MetricType
from metricflow_semantics.errors.error_classes import InformativeUserError
from metricflow_semantics.model.semantic_manifest_lookup import SemanticManifestLookup
from sqlglot import exp

from gateway.errors import GatewayError

log = logging.getLogger(__name__)
for library in ("metricflow", "metricflow_semantics"):  # they log every step of every query
    logging.getLogger(library).setLevel(logging.WARNING)

# MetricFlow wants every table to have a schema, and the gateway's checks want none.
# Tables get this one on the way in, and lose it on the way out.
SCHEMA = "metricflow"
Value = str | int | float | bool


class SqlWriter:
    """What MetricFlow asks of a database client, for writing SQL only.

    It cannot run anything, so MetricFlow has no way around the gateway's checks.
    """

    sql_engine_type = SqlEngine.CLICKHOUSE
    sql_plan_renderer = ClickHouseSqlPlanRenderer()

    def query(self, *args, **kwargs):
        raise RuntimeError("MetricFlow only writes SQL here. The gateway runs it.")

    execute = dry_run = query

    def close(self) -> None:
        pass

    def render_bind_parameter_key(self, bind_parameter_key: str) -> str:
        raise RuntimeError("Bind parameters are not used.")


@dataclass(frozen=True)
class Metric:
    name: str
    label: str
    description: str
    dimensions: dict[str, bool]  # what it can be grouped by, and whether that is a time
    needs_time: bool = False  # growth and running totals mean nothing without metric_time


@dataclass(frozen=True)
class Condition:
    dimension: str  # a name from Metric.dimensions
    grain: str | None
    operator: str
    value: Value | list[Value]


@dataclass
class MetricLayer:
    metrics: dict[str, Metric]
    _engine: MetricFlowEngine | None = None
    _entities: Collection[str] = ()
    # MetricFlow numbers its subqueries with a counter shared by the whole process.
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @classmethod
    def load(cls, raw: dict[str, Any], tables: dict[tuple[str, str], str]) -> "MetricLayer":
        """Offer the metrics whose tables are all in `tables`, which maps (schema, table) to a name."""
        manifest = PydanticSemanticManifest.parse_obj(raw)
        # dbt lists them in a different order from run to run, which would change the SQL.
        manifest.metrics.sort(key=lambda metric: metric.name)
        manifest.semantic_models.sort(key=lambda model: model.name)
        # dbt adds private metrics for its own use, and so does the next step.
        offered = [m.name for m in manifest.metrics if not m.type_params.is_private]
        manifest = PydanticSemanticManifestTransformer.transform(manifest)

        def approve(relation) -> bool:
            name = tables.get((relation.schema_name, relation.alias))
            relation.relation_name = f"{SCHEMA}.{name or relation.alias}"
            return name is not None

        approved = {m.name for m in manifest.semantic_models if approve(m.node_relation)}
        for spine in manifest.project_configuration.time_spines:
            approve(spine.node_relation)  # the checks refuse it if it is not approved
        manifest.semantic_models = [m for m in manifest.semantic_models if m.name in approved]
        by_name = {metric.name: metric for metric in manifest.metrics}
        kept = {name for name in by_name if _sources(name, by_name) <= approved}
        manifest.metrics = [metric for metric in manifest.metrics if metric.name in kept]
        for name in offered:
            if name not in kept:
                log.warning("Metric %s is not offered: it needs a table that is not allowed.", name)
        if not manifest.metrics:
            return cls({})

        engine = MetricFlowEngine(SemanticManifestLookup(manifest), SqlWriter())
        entities = {
            model.name: {e.name for e in model.entities if e.type is EntityType.FOREIGN}
            for model in manifest.semantic_models
        }
        metrics = {}
        for name in offered:
            if name in kept:
                metric = by_name[name]
                own = set.intersection(*(entities[m] for m in _sources(name, by_name)))
                metrics[name] = Metric(
                    name=name,
                    label=_clean(metric.label) or name,
                    description=_clean(metric.description),
                    dimensions=_dimensions(engine, name, own),
                    needs_time=_needs_time(name, by_name),
                )
        return cls(metrics, engine, set.union(*entities.values()))

    def write_sql(
        self,
        metrics: list[str],
        group_by: list[str],
        conditions: list[Condition],
        order_by: list[str],
        limit: int | None,
        dialect: str,
    ) -> exp.Query:
        """The names must have been checked against `metrics` first: some go into templates."""
        # Values are left out of MetricFlow's templates, and put into the finished SQL instead.
        values: dict[str, Value] = {}
        request = MetricFlowQueryRequest.create(
            metric_names=metrics,
            group_by_names=group_by or None,
            where_constraints=[self._where(c, values) for c in conditions] or None,
            order_by_names=order_by or None,
            limit=limit,
        )
        try:
            with self._lock:
                sql = self._engine.explain(request).sql_statement.sql
        except InformativeUserError as error:
            raise GatewayError(f"MetricFlow cannot answer this: {error}") from error

        query = sqlglot.parse_one(sql, read=dialect)
        # MetricFlow ends with SETTINGS join_use_nulls = 1. The gateway refuses settings in a query,
        # and always has that one on: see engines/clickhouse.py.
        query.set("settings", None)
        for table in query.find_all(exp.Table):
            if table.db == SCHEMA:
                table.set("db", None)
        for literal in list(query.find_all(exp.Literal)):
            if literal.is_string and literal.this in values:
                literal.replace(exp.convert(values[literal.this]))

        # MetricFlow sorts the columns its own way, and calls a time without a grain name__day.
        position = {name: number for number, name in enumerate([*group_by, *metrics])}

        def place(column: exp.Expression) -> int:
            name = column.alias_or_name
            return position[name if name in position else name.removesuffix("__day")]

        query.set("expressions", sorted(query.expressions, key=place))
        return query

    def _where(self, condition: Condition, values: dict[str, Value]) -> str:
        def placeholder(value: Value) -> str:
            key = f"__gateway_value_{len(values)}__"
            values[key] = value
            return f"'{key}'"

        name, grain = condition.dimension, condition.grain
        if grain:
            column = f"TimeDimension('{name}', '{grain}')"
        else:
            column = f"{'Entity' if name in self._entities else 'Dimension'}('{name}')"
        if isinstance(condition.value, list):
            right = f"({', '.join(placeholder(value) for value in condition.value)})"
        else:
            right = placeholder(condition.value)
        return f"{{{{ {column} }}}} {condition.operator} {right}"


def _clean(text: str | None) -> str:
    return " ".join((text or "").split())


def _sources(name: str, metrics: dict[str, Any]) -> set[str]:
    """The semantic models a metric reads, through the metrics it is calculated from."""
    params = metrics[name].type_params
    if metrics[name].type is MetricType.SIMPLE:
        return {params.metric_aggregation_params.semantic_model}
    inputs = [source.name for source in metrics[name].input_metrics]
    if metrics[name].type is MetricType.CUMULATIVE:
        inputs = [params.cumulative_type_params.metric.name]
    if metrics[name].type is MetricType.CONVERSION:
        conversion = params.conversion_type_params
        inputs = [conversion.base_metric.name, conversion.conversion_metric.name]
    return {model for source in inputs for model in _sources(source, metrics)}


def _needs_time(name: str, metrics: dict[str, Any]) -> bool:
    params = metrics[name].type_params
    if metrics[name].type is MetricType.CUMULATIVE:
        cumulative = params.cumulative_type_params
        return bool(cumulative.window or cumulative.grain_to_date)
    return any(
        source.offset_window or source.offset_to_grain or _needs_time(source.name, metrics)
        for source in metrics[name].input_metrics
    )


def _dimensions(engine: MetricFlowEngine, metric: str, entities: Collection[str]) -> dict[str, bool]:
    """What a metric can be grouped by, metric_time (the day it counts on) first.

    An entity, such as market, is a key that tables share. A dimension is named after the entity
    that leads to it, such as shop__shop_type. One found two joins away, such as
    order__shop__shop_type, is left out if there is a shorter way to it.
    """
    names = dict.fromkeys(entities, False)
    for dimension in engine.simple_dimensions_for_metrics([metric]):
        names[dimension.granularity_free_dunder_name] = dimension.type is DimensionType.TIME
    for name in list(names):
        shorter = name.split("__")[-2:]
        if name.count("__") > 1 and "__".join(shorter) in names:
            del names[name]
    return dict(sorted(names.items(), key=lambda item: (item[0] != "metric_time", item[0])))
