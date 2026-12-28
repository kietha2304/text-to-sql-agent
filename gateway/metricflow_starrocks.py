"""Lets MetricFlow write SQL for StarRocks, which it does not support itself.

MetricFlow plans a metric query without knowing the database, and a renderer then writes the SQL.
This adds a renderer for StarRocks 4.1, next to those MetricFlow has for Trino, ClickHouse and others.
MetricFlow itself is not changed. Its renderer classes are internal, so its version is pinned.
"""

from enum import Enum

from metricflow.sql.render.expr_renderer import (
    DefaultSqlExpressionRenderer,
    SqlExpressionRenderResult,
)
from metricflow.sql.render.sql_plan_renderer import DefaultSqlPlanRenderer
from metricflow_semantic_interfaces.type_enums.date_part import DatePart
from metricflow_semantic_interfaces.type_enums.time_granularity import TimeGranularity
from metricflow_semantics.errors.error_classes import UnsupportedEngineFeatureError
from metricflow_semantics.sql.sql_bind_parameters import SqlBindParameterSet
from metricflow_semantics.sql.sql_exprs import (
    SqlAddTimeExpression,
    SqlExtractExpression,
    SqlPercentileExpression,
    SqlPercentileFunctionType,
    SqlSubtractTimeIntervalExpression,
)

DATE_PART_FUNCTIONS = {
    DatePart.YEAR: "YEAR",
    DatePart.QUARTER: "QUARTER",
    DatePart.MONTH: "MONTH",
    DatePart.DAY: "DAY",
    DatePart.DOW: "DAYOFWEEK_ISO",  # Monday is 1, as in MetricFlow's other engines
    DatePart.DOY: "DAYOFYEAR",
}
# PERCENTILE_DISC is left out. When a percentile falls between two values, StarRocks picks the higher
# one and the SQL standard the lower one, so a metric would differ from MetricFlow's other engines.
PERCENTILE_FUNCTIONS = {
    SqlPercentileFunctionType.CONTINUOUS: "PERCENTILE_CONT",
    SqlPercentileFunctionType.APPROXIMATE_CONTINUOUS: "PERCENTILE_APPROX",
}


class StarRocks(Enum):
    """Stands in for MetricFlow's list of engines, which cannot be extended."""

    STARROCKS = "StarRocks"

    @property
    def unsupported_granularities(self) -> set[TimeGranularity]:
        """DATE_TRUNC stops at seconds."""
        return {
            TimeGranularity.NANOSECOND,
            TimeGranularity.MICROSECOND,
            TimeGranularity.MILLISECOND,
        }


class StarRocksExpressionRenderer(DefaultSqlExpressionRenderer):
    sql_engine = StarRocks.STARROCKS
    timestamp_data_type = "DATETIME"
    supported_percentile_function_types = tuple(PERCENTILE_FUNCTIONS)

    def visit_extract_expr(self, node: SqlExtractExpression) -> SqlExpressionRenderResult:
        value = self.render_sql_expr(node.arg)
        return SqlExpressionRenderResult(
            f"{DATE_PART_FUNCTIONS[node.date_part]}({value.sql})", value.bind_parameter_set
        )

    def visit_add_time_expr(self, node: SqlAddTimeExpression) -> SqlExpressionRenderResult:
        self._validate_granularity_for_engine(node.granularity)
        # The brackets matter: the count can be a sum, such as the position in a period minus 1.
        value, count = self.render_sql_expr(node.arg), self.render_sql_expr(node.count_expr)
        return SqlExpressionRenderResult(
            f"DATE_ADD({value.sql}, INTERVAL ({count.sql}) {node.granularity.value.upper()})",
            SqlBindParameterSet.merge_iterable(
                (value.bind_parameter_set, count.bind_parameter_set)
            ),
        )

    def visit_subtract_time_interval_expr(
        self, node: SqlSubtractTimeIntervalExpression
    ) -> SqlExpressionRenderResult:
        self._validate_granularity_for_engine(node.granularity)
        value = self.render_sql_expr(node.arg)
        return SqlExpressionRenderResult(
            f"DATE_SUB({value.sql}, INTERVAL {node.count} {node.granularity.value.upper()})",
            value.bind_parameter_set,
        )

    def visit_percentile_expr(self, node: SqlPercentileExpression) -> SqlExpressionRenderResult:
        kind = node.percentile_args.function_type
        if kind not in PERCENTILE_FUNCTIONS:
            raise UnsupportedEngineFeatureError(
                "Discrete percentiles are not supported for StarRocks. Set use_discrete_percentile to "
                "false in the metric."
            )
        value = self.render_sql_expr(node.order_by_arg)
        return SqlExpressionRenderResult(
            f"{PERCENTILE_FUNCTIONS[kind]}({value.sql}, {node.percentile_args.percentile})",
            value.bind_parameter_set,
        )


class StarRocksPlanRenderer(DefaultSqlPlanRenderer):
    EXPR_RENDERER = StarRocksExpressionRenderer()


class SqlWriter:
    """What MetricFlow asks of a database client, for writing SQL only.

    It cannot run anything, so MetricFlow has no way around the gateway's checks.
    """

    sql_engine_type = StarRocks.STARROCKS
    sql_plan_renderer = StarRocksPlanRenderer()

    def query(self, *args, **kwargs):
        raise RuntimeError("MetricFlow only writes SQL here. The gateway runs it.")

    execute = dry_run = query

    def close(self) -> None:
        pass

    def render_bind_parameter_key(self, bind_parameter_key: str) -> str:
        raise RuntimeError("Bind parameters are not used.")
