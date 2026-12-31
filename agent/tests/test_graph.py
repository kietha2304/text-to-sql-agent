"""Run the whole graph with scripted model replies and made-up query results.

test_gateway.py covers the same path with the real gateway.
"""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import pytest
from langchain_core.tools import ToolException, tool

from agent.errors import AgentError
from agent.loop import graph as graph_module
from agent.loop.display import as_text
from agent.loop.graph import MAX_ATTEMPTS, build_graph
from agent.loop.knowledge import list_domains
from agent.loop.history import MAX_ROWS, MAX_TURNS, last_turns, reusable
from agent.tests.scripted_model import (
    CHEAP_MODEL, MODEL, Script, call, calls, checks, cut_off, picks, read, rejects, reply, says, text, thought,
)  # fmt: skip

DRAFT = "GMV was $30.50."
MONTHS = {"columns": ["month", "gmv"], "rows": [["2026-10-01", "10.25"], ["2026-11-01", "30.50"]]}
LINE = {
    "mark": "line",
    "encoding": {
        "x": {"field": "month", "type": "temporal"},
        "y": {"field": "gmv", "type": "quantitative"},
    },
}
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@tool(response_format="content_and_artifact")
def run_sql(sql: str):
    """Run a query."""
    if "gmw" in sql:
        raise ToolException("Unknown column gmw. Did you mean gmv?")
    result = {**MONTHS, "truncated": False, "sql": sql}
    return json.dumps(result), result


async def ask(
    script, question="What was GMV?", history=(), domains=("commercial",), tools=(run_sql,)
):
    """Return the reply, the steps shown to the user, and the requests. The first picks the domain."""
    script = Script([picks(*domains), *script])
    steps, state = {}, {}
    graph = build_graph(script.models(), list(tools))
    async for kind, data in graph.astream(
        {"question": question, "history": history}, stream_mode=["custom", "values"]
    ):
        if kind == "custom":
            steps[data["id"]] = data
        else:
            state = data
    assert not script.left, "not every scripted reply was used"
    return state["reply"], list(steps.values()), script.requests


def outputs(request):
    return [
        item["output"] for item in request["input"] if item.get("type") == "function_call_output"
    ]


async def test_answers_from_a_query_and_shows_the_evidence_to_the_checker():
    script = [
        reply(thought("I need GMV."), call("run_sql", {"sql": "SELECT gmv"})),
        says(DRAFT),
        checks("answer"),
    ]
    answer, steps, (route, first, second, check) = await ask(script)

    assert answer.status == "answer"
    assert answer.blocks == [{"type": "text", "text": DRAFT}]
    assert {t["name"] for t in first["tools"]} == {
        "open_knowledge", "run_sql", "show_chart", "show_table",
    }  # fmt: skip
    assert "Never guess a metric definition" in json.dumps(first["input"][0])  # AGENT.md
    assert outputs(second)[0].startswith("Result r1:\n") and "30.50" in outputs(second)[0]
    assert "SELECT" not in outputs(second)[0]  # the rows are enough
    assert any(item.get("encrypted_content") == "sealed" for item in second["input"])

    assert "tools" not in check
    evidence = read(check["input"][-1])
    for expected in ["What was GMV?", 'run_sql {"sql": "SELECT gmv"}', "30.50", DRAFT]:
        assert expected in evidence
    assert all(request["store"] is False for request in (first, second, check))
    used = [request["model"] for request in (route, first, second, check)]
    assert used == [CHEAP_MODEL, MODEL, MODEL, CHEAP_MODEL]

    assert [step["type"] for step in steps] == ["route", "thinking", "call", "thinking", "check"]
    assert steps[1]["text"] == "I need GMV."
    assert steps[2]["status"] == "done" and steps[2]["result"]["row_count"] == 2


async def test_the_request_says_when_it_was_asked_and_nothing_is_queried_for_it():
    @tool(response_format="content_and_artifact")
    def run_sql(sql: str):
        """Run a query."""
        raise AssertionError("There is nothing to query.")

    script = [says(DRAFT), checks("answer")]
    _, steps, (route, first, check) = await ask(script, tools=[run_sql])
    asked = f"Asked on {datetime.now(UTC):%A %Y-%m-%d} at "
    for sent in (route["input"], read(first["input"][1]), read(check["input"][1])):
        assert asked in sent
    assert [step["type"] for step in steps] == ["route", "thinking", "check"]


async def test_only_the_picked_domain_is_loaded_and_other_files_are_opened_when_needed():
    notes = "domains/commercial/tables/fct_orders.md"
    script = [calls("open_knowledge", path=notes), says(DRAFT), checks("answer")]
    _, _, (route, first, second, check) = await ask(script)

    asked = {question["name"]: question["instructions"] for question in route["questions"]}
    assert set(asked) == set(list_domains())
    assert "GMV, orders" in asked["commercial"]  # what the index in AGENT.md says it is for
    first_files = json.dumps(first["input"][0])
    assert "# Commercial" in first_files and "# Logistics" not in first_files
    assert "It holds every order" not in first_files  # table notes
    assert "It holds every order" in outputs(second)[0]
    assert "It holds every order" in read(check["input"][-1])


async def test_a_request_outside_every_domain_still_gets_a_reply():
    script = [says("I only cover the marketplace."), checks("no_answer")]
    answer, _, _ = await ask(script, "What is the weather?", domains=())
    assert answer.status == "no_answer"


async def test_a_rejected_draft_goes_back_with_the_reason():
    script = [
        says("About 30."), *rejects("No query was run."),
        calls("run_sql", sql="SELECT gmv"), says(DRAFT), checks("answer"),
    ]  # fmt: skip
    answer, steps, requests = await ask(script)

    assert as_text(answer.blocks) == DRAFT
    assert [request["model"] for request in requests[2:4]] == [CHEAP_MODEL, MODEL]
    assert (
        requests[2]["input"] == requests[3]["input"]
    )  # the second does not see what the first said
    assert "About 30." in json.dumps(requests[4]["input"])  # it still sees its earlier work
    assert "No query was run." in read(requests[4]["input"][-1])
    assert [step["verdict"] for step in steps if step["type"] == "check"] == ["retry", "answer"]


async def test_a_draft_that_only_the_cheap_checker_rejects_goes_to_the_user():
    script = [says(DRAFT), checks("retry", "Add a caveat."), checks("answer", "It is correct.")]
    answer, steps, _ = await ask(script)
    assert (answer.status, as_text(answer.blocks)) == ("answer", DRAFT)
    [check] = [step for step in steps if step["type"] == "check"]
    assert (check["verdict"], check["reason"]) == ("answer", "It is correct.")


async def test_gives_up_after_the_last_attempt_without_showing_the_draft():
    script = [says("Maybe 70."), *rejects("Not backed by a query.")] * MAX_ATTEMPTS
    answer, _, requests = await ask(script)

    assert MAX_ATTEMPTS == 5
    assert len(requests) == 16
    assert answer.status == "no_answer"
    assert "Not backed by a query." in as_text(answer.blocks)
    assert "Maybe 70." not in as_text(answer.blocks)


@pytest.mark.parametrize("verdict", ["clarify", "no_answer"])
async def test_can_ask_the_user_or_say_the_data_cannot_answer(verdict):
    answer, _, _ = await ask([says("Which do you mean?"), checks(verdict)])
    assert (answer.status, as_text(answer.blocks)) == (verdict, "Which do you mean?")


@pytest.mark.parametrize("verdict", ["clarify", "answer"])
async def test_a_reply_can_end_with_options_which_later_questions_still_see(verdict):
    draft = (
        "It depends.\n\n[[options]]\n? Sales | Which sales?\n- **GMV** | Confirmed orders\n"
        "2. Revenue\n\n? When | Which period?\n- November"
    )
    answer, _, (*_, check) = await ask([says(draft), checks(verdict)])
    assert answer.blocks == [
        {"type": "text", "text": "It depends."},
        {
            "type": "options",
            "questions": [
                {
                    "tab": "Sales",
                    "question": "Which sales?",
                    "options": [
                        {"label": "GMV", "detail": "Confirmed orders"},
                        {"label": "Revenue", "detail": ""},
                    ],
                },
                {
                    "tab": "When",
                    "question": "Which period?",
                    "options": [{"label": "November", "detail": ""}],
                },
            ],
        },
    ]
    assert "[[options]]" in read(check["input"][-1])

    # Before there could be several questions, a saved reply held one list.
    older = [{"type": "options", "options": [{"label": "Net sales", "detail": ""}]}]
    history = [
        {"question": "What were sales?", "blocks": blocks, "steps": []}
        for blocks in (older, answer.blocks)
    ]
    _, _, (_, first, _) = await ask([says(DRAFT), checks("answer")], "Sales: GMV", history)
    seen = read(first["input"][1])
    assert "[[options]]\n- Net sales\n" in seen
    assert "? Sales | Which sales?\n- GMV | Confirmed orders\n- Revenue\n? When | " in seen


async def test_what_to_ask_next_is_one_list_without_a_question():
    draft = f"{DRAFT}\n\n[[options]]\n- Which markets grew? | GMV by market"
    answer, _, _ = await ask([says(draft), checks("answer")])
    [group] = answer.blocks[1]["questions"]
    assert group == {
        "tab": "",
        "question": "",
        "options": [{"label": "Which markets grew?", "detail": "GMV by market"}],
    }


async def test_explores_in_rounds_and_one_failed_query_does_not_lose_the_others():
    script = [
        reply(
            call("run_sql", {"sql": "SELECT 1"}),
            call("run_sql", {"sql": "SELECT gmw"}),
            call("no_such_tool", {}),
            call("open_knowledge", {"file": "AGENT.md"}),
            call("run_sql", '{"sql": "SEL'),
        ),
        calls("run_sql", sql="SELECT 2"),
        says(DRAFT),
        checks("answer"),
    ]
    _, steps, requests = await ask(script)

    bad_json, good, unknown_column, unknown_tool, bad_input = outputs(requests[2])
    assert good.startswith("Result r1:")
    assert "Did you mean gmv" in unknown_column
    assert "no_such_tool" in unknown_tool and "path" in bad_input and "not valid JSON" in bad_json
    assert outputs(requests[3])[-1].startswith("Result r5:")  # ids never repeat
    assert [s["status"] for s in steps if s["type"] == "call"] == [
        "done", "error", "error", "error", "done",
    ]  # fmt: skip


async def test_a_rounds_calls_run_at_the_same_time_up_to_the_limit(monkeypatch):
    monkeypatch.setattr(graph_module, "MAX_PARALLEL", 2)
    pair = asyncio.Barrier(2)
    running, most = 0, 0

    @tool
    async def slow_query(name: str) -> str:
        """Finish only once another call is running too, so calls made in turn would time out."""
        nonlocal running, most
        running += 1
        most = max(most, running)
        async with asyncio.timeout(5):
            await pair.wait()
        running -= 1
        return f"result {name}"

    together = reply(*(call("slow_query", {"name": name}) for name in "abcd"))
    _, _, requests = await ask([together, says(DRAFT), checks("answer")], tools=[slow_query])

    assert most == 2
    assert outputs(requests[2]) == ["result a", "result b", "result c", "result d"]


async def test_out_of_rounds_the_model_must_reply_with_what_it_has(monkeypatch):
    monkeypatch.setattr(graph_module, "MAX_ROUNDS", 2)
    query = calls("run_sql", sql="SELECT 1")
    script = [query, calls("run_sql", sql="SELECT 2"), says(DRAFT), checks("answer")]
    answer, _, (_, first, second, last, _) = await ask(script)

    assert as_text(answer.blocks) == DRAFT
    assert "at most 2 rounds" in json.dumps(first["input"][0])
    assert [r["tool_choice"] for r in (first, second, last)] == ["auto", "auto", "none"]
    assert "You have no rounds left" in read(last["input"][-1])


async def test_a_chart_shows_the_query_result_where_the_reply_puts_it():
    script = [
        calls("run_sql", sql="SELECT 1"),
        calls("show_chart", result="r1", title="GMV by month", spec=LINE),
        says("It tripled.\n\n[[d2]]\n\nNovember was the best month."),
        checks("answer"),
    ]
    answer, _, requests = await ask(script)

    before, chart, after = answer.blocks
    assert (before["text"], after["text"]) == ("It tripled.", "November was the best month.")
    assert (chart["type"], chart["title"], chart["spec"]) == ("chart", "GMV by month", LINE)
    assert chart["rows"] == [["2026-10-01", 10.25], ["2026-11-01", 30.5]]  # numbers, not text
    assert "[[d2]]" in outputs(requests[3])[-1]


async def test_a_chart_that_was_never_made_is_sent_back_without_asking_the_checker():
    script = [says("Look:\n\n[[d9]]"), says(DRAFT), checks("answer")]
    answer, _, requests = await ask(script)
    assert as_text(answer.blocks) == DRAFT
    assert "no chart or table d9" in read(requests[2]["input"][-1])


async def test_a_follow_up_comes_with_the_conversation():
    history = [{
        "question": "What was GMV?",
        "blocks": [
            {"type": "text", "text": DRAFT},
            {"type": "chart", "title": "GMV by month", "spec": LINE, "truncated": False, **MONTHS},
        ],
        "steps": [
            {"type": "call", "tool": "run_sql", "input": {"sql": "SELECT gmv"}, "status": "done"},
            {"type": "call", "tool": "run_sql", "input": {"sql": "SELECT gmw"}, "status": "error"},
        ],
    }]  # fmt: skip
    script = [says(DRAFT), checks("answer")]
    _, _, requests = await ask(script, "And by market?", history)
    route, *others = requests
    for sent in [route["input"], *(read(request["input"][1]) for request in others)]:
        for expected in [
            "What was GMV?",
            DRAFT,
            "[chart: GMV by month]",
            "SELECT gmv",
            "And by market?",
        ]:
            assert expected in sent
        assert "SELECT gmw" not in sent


async def turn(script, question, history=(), **more):
    """Ask, and return the turn as the web chat saves it, with the requests."""
    answer, steps, requests = await ask(script, question, history, **more)
    saved = {"question": question, "blocks": answer.blocks, "steps": steps}
    return json.loads(json.dumps(saved)), requests


async def first_turn():
    script = [
        calls("run_sql", sql="SELECT gmv"),
        calls("show_chart", result="r1", title="GMV by month", spec=LINE),
        says("It tripled.\n\n[[d2]]"),
        checks("answer"),
    ]
    return (await turn(script, "How did GMV develop?"))[0]


async def test_what_was_found_before_answers_a_later_question_without_a_query():
    first = await first_turn()
    script = [says("Still tripled.\n\n[[t1d2]]"), checks("answer")]
    second, (route, think, check) = await turn(script, "How did GMV develop?", [first])

    assert not [step for step in second["steps"] if step["type"] == "call"]
    shown = second["blocks"][1]
    assert (shown["id"], shown["spec"], shown["rows"]) == (
        "t1d2", LINE, [["2026-10-01", 10.25], ["2026-11-01", 30.5]],
    )  # fmt: skip
    for request in (think, check):
        sent = read(request["input"][1])
        assert "Result t1r1:\nmonth | gmv\n2026-10-01 | 10.25\n2026-11-01 | 30.50\n" in sent
        assert "[chart t1d2: GMV by month] from result t1r1" in sent
        assert sent.count("2026-10-01") == 1  # the rows are paid for once
    assert "It tripled." in route["input"] and "2026-10-01" not in route["input"]

    # The third question draws the result of the first in another way, and shows its chart again.
    bars = {**LINE, "mark": "bar"}
    script = [
        calls("show_chart", result="t1r1", title="GMV in bars", spec=bars),
        says("[[d1]]\n\n[[t1d2]]"),
        checks("answer"),
    ]
    third, (_, think, *_) = await turn(script, "As bars?", [first, second])
    assert read(think["input"][1]).count("[chart t1d2: GMV by month] from result t1r1") == 2
    assert [(block["id"], block["spec"]) for block in third["blocks"]] == [
        ("d1", bars), ("t1d2", LINE),
    ]  # fmt: skip
    version, now = first["steps"][0]["version"], datetime.now(UTC)
    found = {each["id"]: each for each in reusable([first, second, third], version, now)}
    assert set(found) == {"t1r1", "t1d2", "t3d1"}
    assert found["t3d1"]["result"] == "t1r1"
    # The second question showed the chart of the first again. That does not make it any newer.
    assert not reusable([hours_ago(first, 2), second], version, now)


def kept(request):
    """What OpenAI keeps of a request, as far as each mark: the tools come before the messages."""
    seen, found = json.dumps(request.get("tools")), []
    for message in request["input"]:
        content = message.get("content")
        for part in content if isinstance(content, list) else []:
            seen += part["text"]
            if part.get("prompt_cache_breakpoint") == {"mode": "explicit"}:
                found.append(seen)
    return found


async def test_later_questions_start_with_what_openai_still_has():
    script = [says(DRAFT), checks("answer")]
    one, first = await turn(script, "What was GMV?", domains=["logistics", "commercial"])
    two, second = await turn(script, "And by market?", [one], domains=["commercial", "logistics"])
    _, third = await turn(script, "And in Vietnam?", [one, two], domains=["commercial"] * 2)

    # One after the shared files, one after each domain and one after each turn.
    for step in (1, 2):
        before, after, other_domain = (kept(requests[step]) for requests in (first, second, third))
        assert [len(before), len(after), len(other_domain)] == [3, 4, 4]
        assert before == after[:3]
        assert before[:2] == other_domain[:2]
        assert "# Commercial" not in before[0] and "GLOSSARY.md" in before[0]
    # What is only in one request is not kept, but every round of the analyst starts with the last.
    modes = [request.get("prompt_cache_options") for request in third[1:]]
    assert modes == [None, {"mode": "explicit"}]


def hours_ago(turn, hours):
    """The same turn, as if it was asked that long ago."""
    route, *steps = turn["steps"]
    at = datetime.fromisoformat(route["at"]) - timedelta(hours=hours)
    return {**turn, "steps": [{**route, "at": at.isoformat()}, *steps]}


async def test_after_two_hours_what_was_found_before_is_queried_again():
    first = hours_ago(await first_turn(), 2)
    script = [
        says("Still tripled.\n\n[[t1d2]]"),
        calls("show_chart", result="t1r1", title="GMV by month", spec=LINE),
        says(DRAFT),
        checks("answer"),
    ]
    _, (_, think, again, last, _) = await turn(script, "And now?", [first])
    sent = read(think["input"][1])
    assert "t1r1" not in sent and "t1d2" not in sent
    assert "It tripled." in sent and "[chart: GMV by month]" in sent  # still there to refer to
    assert "no chart or table t1d2" in read(again["input"][-1])
    assert "There is no result 't1r1'" in outputs(last)[0]


def test_only_whole_results_of_the_last_turns_are_used_again():
    now = datetime.now(UTC)

    def asked(rows, row_count=None, version="v", minutes=0):
        result = {"id": "r1", "columns": ["n"], "rows": [[1]] * rows, "truncated": False}
        call = {"type": "call", "tool": "run_sql", "input": {}, "status": "done"}
        return {
            "question": "?",
            "blocks": [],
            "steps": [
                {
                    "type": "route",
                    "version": version,
                    "at": (now - timedelta(minutes=minutes)).isoformat(),
                },
                {**call, "result": {**result, "row_count": row_count or rows}},
                {**call, "status": "error"},
            ],
        }

    def ids(history):
        return [each["id"] for each in reusable(history, "v", now)]

    assert MAX_TURNS == 10
    assert ids([asked(1)] * 25) == [f"t{number}r1" for number in range(25, 15, -1)]
    # Between 6 and 10 turns, which start at the same one for five questions in a row.
    starts = [last_turns([asked(1)] * count)[0][0] for count in range(1, 22)]
    assert starts == [1] * 10 + [6] * 5 + [11] * 5 + [16]
    assert ids([asked(1), asked(100, row_count=101), asked(1, version="older")]) == ["t1r1"]
    assert ids([asked(1), asked(MAX_ROWS), asked(1)]) == ["t3r1", "t1r1"]
    assert ids([asked(1, minutes=120), asked(1, minutes=119)]) == ["t2r1"]
    older = asked(1)
    del older["steps"][0]["at"]  # saved before the time was kept
    assert ids([older]) == []


async def test_a_cut_off_reply_is_never_used():
    with pytest.raises(AgentError, match="length"):
        await ask([cut_off("GMV was 3")])
    with pytest.raises(AgentError, match="decision"):
        await ask([says(DRAFT), cut_off('{"verdict": "answer", "rea')])
    with pytest.raises(AgentError, match="empty"):
        await ask([reply(text(""))])
