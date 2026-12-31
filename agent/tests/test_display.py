import pytest
from langchain_core.tools import ToolException

from agent.loop.display import check_colours, check_spec, names, numbers_as_numbers, rows_as_text

COLUMNS = ["month", "market", "gmv"]
X = {"field": "month", "type": "temporal"}
Y = {"field": "gmv", "type": "quantitative"}


@pytest.mark.parametrize(
    "spec",
    [
        {"mark": "line", "encoding": {"x": X, "y": Y, "color": {"field": "market"}}},
        {
            "transform": [{"calculate": "datum.gmv / 1000", "as": "thousands"}],
            "mark": "bar",
            "encoding": {"x": X, "y": {"field": "thousands", "type": "quantitative"}},
        },
        {"vconcat": [{"mark": "bar", "encoding": {"x": X, "y": Y}}] * 2},
        {"facet": {"field": "market"}, "spec": {"mark": "area", "encoding": {"x": X, "y": Y}}},
    ],
)
def test_any_kind_of_chart_is_accepted(spec):
    check_spec(spec, COLUMNS)


@pytest.mark.parametrize(
    ("spec", "problem"),
    [
        ({"mark": "bar", "encoding": {"x": X, "y": {"field": "gmw"}}}, "no column 'gmw'"),
        ({"mark": "bars", "encoding": {"x": X, "y": Y}}, "bars"),
        # Numbers that are not from the query, and an address the browser would open.
        ({"layer": [{"data": {"values": [{"gmv": 9}]}, "mark": "bar"}]}, "Leave out data"),
        ({"mark": "image", "encoding": {"url": {"value": "https://example.com"}}}, "Leave out url"),
    ],
)
def test_a_chart_that_would_not_draw_or_is_not_from_the_result_is_refused(spec, problem):
    with pytest.raises(ToolException, match=problem):
        check_spec(spec, COLUMNS)


def test_more_groups_than_colours_are_refused():
    colour = {"mark": "line", "encoding": {"color": {"field": "market", "type": "nominal"}}}
    rows = [["2026-01-01", f"m{number}", 1] for number in range(7)]
    check_colours(colour, {"columns": COLUMNS, "rows": rows[:6]})
    with pytest.raises(ToolException, match="market has 7 values"):
        check_colours(colour, {"columns": COLUMNS, "rows": rows})


def test_the_model_can_tell_no_rows_no_value_and_a_cut_off_result_apart():
    result = {"columns": ["day", "gmv"], "rows": [["2026-01-01", None], ["", 0]]}
    whole = rows_as_text({**result, "truncated": False})
    assert whole == "day | gmv\n2026-01-01 | null\n | 0"
    assert "more rows than the limit" in rows_as_text({**result, "truncated": True})
    assert "... and 1 more rows" in rows_as_text({**result, "truncated": False}, max_rows=1)
    assert "(no rows)" in rows_as_text({**result, "rows": [], "truncated": False})


def test_amounts_become_numbers_and_names_that_look_like_numbers_do_not():
    result = {
        "columns": ["gmv", "phone", "campaign"],
        "rows": [["1.50", "0123", "10.10"], [None, "7", "11.11"]],
        "truncated": False,
    }
    campaigns = {
        "mark": "bar",
        "encoding": {"y": {"field": "campaign", "type": "nominal"}, "x": Y},
    }
    assert numbers_as_numbers(result, names(campaigns))["rows"] == [
        [1.5, "0123", "10.10"],
        [None, "7", "11.11"],
    ]
