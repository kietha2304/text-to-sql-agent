import pytest

from evals.runner.scoring import facts, missing, moved

RATE = facts(["shop_type", "response_rate"], [["mall", 0.97353], ["standard", 0.84869]])


def text(content):
    return [{"type": "text", "text": content}]


def table(columns, rows, **labels):
    shown = [{"column": name, "label": labels.get(name, name)} for name in columns]
    return [{"type": "table", "title": "", "shown": shown, "columns": columns, "rows": rows}]


@pytest.mark.parametrize(
    ("right", "shown"),
    [
        (2494, "**2,494 orders** were placed"),
        (2494, "about 2.5K orders"),
        ("164179.915188502910", "Delivery cost **$164,180**."),
        ("164179.915188502910", "US$164.2K in total"),
        (0.07452865, "7.45% of orders"),
        (0.07452865, "7.5 percent"),
        (1.62195, "$1.62 for each dollar"),
        (3_410_000, "$3.4 million"),
        (0, "0 orders are late"),
        (3, "3 orders are late"),
        (5000, "In May 5,000 orders were late"),
    ],
)
def test_a_rounded_number_counts(right, shown):
    assert not missing(facts(["value"], [[right]]), text(shown))


@pytest.mark.parametrize(
    ("right", "shown"),
    [
        (2494, "2,490 orders"),  # nothing says it is rounded
        (2494, "2,495 orders"),
        (0.07452865, "7.6%"),
        (0.07452865, "it grew by 7.45 orders"),
        (1_400_000, "$1 million"),
        (0, "10 orders are late"),
        (0.976, "from November 1 on"),
        (0.976, "all but 1 shop"),
        (28, "on 2026-11-28"),
        (30, "for November 1–30, 2026"),
        (2026, "in November 2026 and on Dec 3, 2026"),
        (3, "see r3"),
        (5, "nothing at all"),
    ],
)
def test_another_number_does_not(right, shown):
    assert missing(facts(["value"], [[right]]), text(shown))


def test_a_number_has_to_be_next_to_its_name():
    assert not missing(RATE, text("- Mall: 97.4%\n- **Standard** shops: 84.9%"))
    assert missing(RATE, text("- Mall: 84.9%\n- Standard: 97.4%")) == RATE
    assert missing(RATE, text("- Mall: 97.4%")) == [RATE[1]]


def test_names_may_be_written_another_way():
    right = facts(["reason", "orders"], [["out_of_stock", 12], ["delivery_failed", 7]])
    assert not missing(right, text("- Out-of-stock: 12\n- Failed delivery: 7"))


def test_tables_and_charts_count():
    rows = [["mall", 0.9735], ["standard", 0.8487]]
    assert not missing(RATE, table(["type", "rate"], rows))
    assert not missing(RATE, table(["mall", "standard"], [[0.9735, 0.8487]]))
    assert not missing(
        RATE, table(["type", "rate"], [["mall", 97.35], ["standard", 84.87]], rate="Rate, %")
    )
    spec = {"encoding": {"x": {"field": "rate"}, "y": {"field": "type"}}}
    chart = {"type": "chart", "title": "", "spec": spec, "columns": ["type", "rate"], "rows": rows}
    assert not missing(RATE, [chart])


def test_what_the_user_cannot_see_does_not():
    hidden = table(["type", "rate"], [["mall", 0.9735], ["standard", 0.8487]])
    hidden[0]["shown"].pop()
    assert missing(RATE, hidden) == RATE
    options = {
        "type": "options",
        "questions": [{"options": [{"label": "Mall 97.4%, standard 84.9%"}]}],
    }
    assert missing(RATE, [options]) == RATE


def test_a_number_about_right_now_can_move_while_the_agent_works():
    before, after = (facts(["overdue"], [[count]]) for count in (2570, 2572))
    for shown, right in {2569: False, 2570: True, 2571: True, 2572: True, 2573: False}.items():
        assert bool(missing(moved(before, after), text(f"{shown:,} are overdue"))) != right
