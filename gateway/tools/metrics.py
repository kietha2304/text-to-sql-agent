"""list_metrics and query_metrics.

This checks the names and values. MetricFlow writes the SQL, in metric_layer.py.
"""

import difflib
from collections.abc import Iterable
from typing import Annotated, Literal

from pydantic import BaseModel, Field
from sqlglot import exp

from gateway.errors import GatewayError
from gateway.metric_layer import Condition, Metric, Value
from gateway.pipeline import Gateway, QueryResult

MATCHES = 20  # metrics a search returns
DETAILED = 5  # of those, the ones listed with their dimensions, which are long
GRAINS = ("day", "week", "month", "quarter", "year")


class Filter(BaseModel):
    dimension: str = Field(description="Dimension name, such as subscription__status")
    operator: Literal["=", "!=", ">", ">=", "<", "<=", "in"]
    value: Value | list[Value] = Field(description="A value, or a list for 'in'. Dates: YYYY-MM-DD")


class MetricInfo(BaseModel):
    name: str
    label: str
    description: str
    dimensions: list[str] | None = Field(None, description="Left out when many metrics are listed")
    time_dimensions: list[str] | None = Field(None, description="Can take a grain, such as __month")


def list_metrics(gateway: Gateway, search: str | None = None) -> list[MetricInfo]:
    """Every metric by name, or the best matches for the search."""
    found = sorted(gateway.catalog.metrics.values(), key=lambda m: m.name)
    if search:
        words = search.lower().replace("_", " ").split()

        def score(metric: Metric) -> int:
            title = f"{metric.name} {metric.label}".lower()
            text = metric.description.lower()
            exact = 100 * (metric.name.split("_") == words)
            return exact + sum(3 * (word in title) + (word in text) for word in words)

        # Of two equal matches, the shorter name is the plainer metric: gmv before gmv_growth.
        ranked = sorted((-score(metric), len(metric.name), metric.name) for metric in found)
        found = [gateway.catalog.metrics[name] for points, _, name in ranked if points][:MATCHES]

    result = []
    for number, metric in enumerate(found):
        info = MetricInfo(name=metric.name, label=metric.label, description=metric.description)
        if number < DETAILED and (search or len(found) <= DETAILED):
            info.dimensions = [name for name, is_time in metric.dimensions.items() if not is_time]
            info.time_dimensions = [name for name, is_time in metric.dimensions.items() if is_time]
        result.append(info)
    return result


def query_metrics(
    gateway: Gateway,
    metrics: Annotated[list[str], Field(min_length=1)],
    group_by: list[str] | None = None,
    filters: list[Filter] | None = None,
    order_by: list[str] | None = None,
    limit: Annotated[int, Field(ge=1)] | None = None,
) -> QueryResult:
    query = build_query(gateway, metrics, group_by or [], filters or [], order_by or [], limit)
    return gateway.run(query.sql(gateway.engine.dialect))


def build_query(
    gateway: Gateway,
    metric_names: list[str],
    group_by: list[str],
    filters: list[Filter],
    order_by: list[str],
    limit: int | None,
) -> exp.Query:
    """Check every name, so a typing mistake gets a suggestion, then have the SQL written."""
    layer = gateway.catalog.metric_layer
    names = list(dict.fromkeys(metric_names))
    metrics = [find(name, layer.metrics, "metric") for name in names]
    known = {name for metric in layer.metrics.values() for name in metric.dimensions}
    groups = list(dict.fromkeys(group_by))
    grouped = {split_dimension(name, metrics, known)[0] for name in groups}
    for metric in metrics:
        if metric.needs_time and "metric_time" not in grouped:
            raise GatewayError(f"{metric.name} needs a time in group_by, such as metric_time__month.")
    for name in order_by:
        find(name.removeprefix("-"), [*groups, *names], "order_by field")
    conditions = [condition(item, metrics, known) for item in filters]
    return layer.write_sql(names, groups, conditions, order_by, limit, gateway.engine.dialect)


def split_dimension(name: str, metrics: list[Metric], known: set[str]) -> tuple[str, str | None]:
    """Split order__order_date__month into the dimension and month. Every metric must have it."""
    shared = {n: t for n, t in metrics[0].dimensions.items() if all(n in m.dimensions for m in metrics)}
    base, _, grain = name.rpartition("__")
    if grain not in GRAINS or base not in known:
        base, grain = name, ""
    if base in known and base not in shared:
        raise GatewayError(
            f"{base} is not available for all of these metrics. They share: "
            f"{', '.join(shared) or 'nothing, so query them separately'}."
        )
    is_time = find(base, shared, "dimension")
    if grain and not is_time:
        raise GatewayError(f"{base} is not a time dimension, so it cannot take a grain.")
    return base, (grain or "day") if is_time else None


def condition(item: Filter, metrics: list[Metric], known: set[str]) -> Condition:
    dimension, grain = split_dimension(item.dimension, metrics, known)
    if item.operator == "in" and (not isinstance(item.value, list) or not item.value):
        raise GatewayError("The 'in' operator needs a list with at least one value.")
    if item.operator != "in" and isinstance(item.value, list):
        raise GatewayError(f"The {item.operator!r} operator needs a single value, not a list.")
    return Condition(dimension, grain, item.operator, item.value)


def find(name: str, options: dict | Iterable[str], kind: str):
    """Look up a name, suggesting close matches so the model can correct itself."""
    names = list(options)
    if name in names:
        return options[name] if isinstance(options, dict) else name
    close = difflib.get_close_matches(name, names, n=3)
    hint = f"Did you mean {', '.join(close)}?" if close else f"Available: {', '.join(names)}."
    raise GatewayError(f"Unknown {kind} {name!r}. {hint}")
