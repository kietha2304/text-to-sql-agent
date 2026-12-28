from concurrent.futures import ThreadPoolExecutor

import pytest

from gateway.errors import GatewayError
from gateway.tools.metrics import Filter, build_query, list_metrics, query_metrics


def test_list_metrics(gateway):
    # Only the defined ones, not those MetricFlow adds for its own use.
    assert [m.name for m in list_metrics(gateway)] == [
        "active_customers", "all_customers", "billed", "median_mrr", "mrr", "mrr_30_days",
        "mrr_growth", "mrr_per_customer", "total",
    ]  # fmt: skip
    assert [m.name for m in list_metrics(gateway, "per customer")] == [
        "mrr_per_customer", "all_customers", "active_customers",
    ]  # fmt: skip
    assert list_metrics(gateway)[0].dimensions is None  # too many to list them all
    mrr = list_metrics(gateway, "mrr")[0]
    assert mrr.name == "mrr"
    assert mrr.dimensions == ["customer", "subscription__status"]
    assert mrr.time_dimensions == ["metric_time", "subscription__started_on"]


def test_a_metric_on_two_tables_offers_only_what_both_have(gateway):
    total = list_metrics(gateway, "total both kinds")[0]
    assert (total.dimensions, total.time_dimensions) == (["customer"], ["metric_time"])


def test_ratio(gateway):
    result = query_metrics(gateway, ["mrr_per_customer", "active_customers"])
    assert result.rows == [[30.25, 2]]  # its filter leaves out the customer on a trial
    trial = Filter(dimension="subscription__status", operator="=", value="trialing")
    assert query_metrics(gateway, ["mrr_per_customer"], filters=[trial]).rows == [[None]]


def test_two_tables_are_added_up_apart_and_never_joined(gateway):
    names = ["total", "mrr", "billed"]
    # 999 and 500 of the other account are in neither number.
    assert query_metrics(gateway, names).rows == [["80.50", "60.50", "20.00"]]
    by_customer = query_metrics(gateway, names, group_by=["customer"], order_by=["customer"])
    assert by_customer.rows == [
        ["c1", "42.50", "30.50", "12.00"],
        ["c2", "30.00", "30.00", "0.00"],
        # c3 is only on a trial, which no metric here counts.
        ["c4", None, None, "8.00"],  # only an invoice
    ]


def test_metric_time_is_each_tables_own_day(gateway):
    month = "metric_time__month"
    since = Filter(dimension="metric_time", operator="<", value="2026-03-01")
    result = query_metrics(gateway, ["mrr", "billed"], [month], [since], order_by=[month])
    assert [[row[0][:7], *row[1:]] for row in result.rows] == [
        ["2026-01", "30.50", "12.00"],
        ["2026-02", "30.00", "0.00"],
    ]


def test_metrics_with_different_filters(gateway):
    result = query_metrics(gateway, ["active_customers", "all_customers", "mrr"])
    assert result.columns == ["active_customers", "all_customers", "mrr"]
    assert result.rows == [[2, 3, "60.50"]]


def test_group_by_month_and_order(gateway):
    month = "subscription__started_on__month"
    result = query_metrics(gateway, ["mrr"], group_by=[month], order_by=[f"-{month}"])
    assert [[row[0][:10], row[1]] for row in result.rows] == [
        ["2026-02-01", "30.00"],
        ["2026-01-01", "30.50"],
    ]


def test_filters(gateway):
    def count(*filters):
        return query_metrics(gateway, ["all_customers"], filters=list(filters)).rows[0][0]

    status, started = "subscription__status", "subscription__started_on"
    assert count(Filter(dimension=status, operator="in", value=["trialing"])) == 1
    assert count(
        Filter(dimension=started, operator=">=", value="2026-02-01"),
        Filter(dimension=started, operator="<", value="2026-02-11"),
    ) == 1
    # Text that tries to break out of the quotes is just text.
    for attack in ["x' OR '1'='1", "x\\' OR 1=1 -- ", "x\\"]:
        assert count(Filter(dimension=status, operator="=", value=attack)) == 0


def by_time(gateway, metric, grain, *filters):
    name = f"metric_time__{grain}"
    rows = query_metrics(gateway, [metric], [name], list(filters), order_by=[name]).rows
    return {row[0][:10]: row[1] for row in rows if row[1] is not None}


def test_growth_compares_with_the_month_before(gateway):
    assert by_time(gateway, "mrr_growth", "month") == {"2026-02-01": "-0.50"}
    # The filter is on the month asked for, and does not hide the month before it.
    february = Filter(dimension="metric_time__month", operator="=", value="2026-02-01")
    assert by_time(gateway, "mrr_growth", "month", february) == {"2026-02-01": "-0.50"}


def test_running_total(gateway):
    days = by_time(gateway, "mrr_30_days", "day")
    # 10.50 from 5 January counts for 30 days, and 20.00 joins it on the 20th.
    assert [days[d] for d in ("2026-01-05", "2026-01-20", "2026-02-03", "2026-02-04")] == [
        "10.50", "30.50", "30.50", "20.00",
    ]  # fmt: skip


def test_percentile(gateway):
    assert float(query_metrics(gateway, ["median_mrr"]).rows[0][0]) == 15.25


@pytest.mark.parametrize("grain", ["day", "week", "month", "quarter", "year"])
def test_every_grain(gateway, grain):
    assert by_time(gateway, "mrr", grain)


def test_a_ratio_with_order_and_limit(gateway):
    """StarRocks 4.1 fails to plan this without the setting in engines/starrocks.py."""
    names = ["customer"]
    result = query_metrics(gateway, ["mrr_per_customer"], names, order_by=names, limit=5)
    assert result.rows == [["c1", 30.5], ["c2", 30.0]]


def test_a_name_that_is_a_reserved_word(gateway):
    """MetricFlow does not quote names, and an entity may be called order."""
    assert gateway.run("SELECT 1 AS order").rows == [[1]]


def test_calls_at_the_same_time(gateway):
    def ask(number):
        month = "metric_time__month" if number % 2 else "metric_time__quarter"
        return build_query(gateway, ["total", "mrr"], [month], [], [], None).sql("starrocks")

    expected = [ask(0), ask(1)]
    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(ask, range(40))) == expected * 20


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"metrics": ["mrrr"]}, "Did you mean mrr"),
        ({"metrics": ["customers"]}, "Unknown metric"),
        ({"metrics": ["mrr", "billed"], "group_by": ["subscription__status"]}, "They share: "),
        ({"metrics": ["total"], "group_by": ["custmer"]}, "Did you mean customer"),
        ({"metrics": ["mrr"], "group_by": ["status"]}, "Unknown dimension"),
        ({"metrics": ["mrr"], "group_by": ["subscription__status__month"]}, "not a time dimension"),
        ({"metrics": ["mrr", "mrr_growth"]}, "mrr_growth needs a time in group_by"),
        ({"metrics": ["mrr_30_days"], "group_by": ["customer"]}, "needs a time in group_by"),
        ({"metrics": ["mrr"], "order_by": ["1; DROP TABLE t"]}, "Unknown order_by"),
    ],
)
def test_helpful_errors(gateway, arguments, message):
    with pytest.raises(GatewayError, match=message):
        query_metrics(gateway, **arguments)
