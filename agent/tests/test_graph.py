"""Run the whole graph against the real gateway, with Claude's replies scripted.

The replies are fed in at the HTTP level, so the requests the SDK builds are real too.
"""

import asyncio
import json
import os

import anyio
import httpx2
import pytest
from anthropic import AsyncAnthropic, DefaultAsyncHttpxClient, beta_async_tool

from agent.errors import AgentError
from agent.loop import graph as graph_module
from agent.loop.gateway import gateway_tools
from agent.loop.graph import MAX_ATTEMPTS, build_graph
from agent.loop.knowledge import ROOT

DRAFT = "MRR is 60.50."
pytestmark = pytest.mark.anyio


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def tools(tmp_path_factory):
    """One gateway for all tests: it is read-only and keeps nothing between calls."""
    if "STARROCKS_TEST_PORT" not in os.environ:
        pytest.skip("STARROCKS_TEST_PORT is not set")
    folder = tmp_path_factory.mktemp("sample")
    command = ["uv", "run", "--project", "gateway", "python", "-m", "agent.tests.sample_data"]
    await anyio.run_process([*command, str(folder)], cwd=ROOT)
    async with gateway_tools(folder / "gateway.env") as tools:
        yield tools


def reply(*content, stop_reason="end_turn"):
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-6",
        "content": list(content),
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def says(text):
    return reply({"type": "text", "text": text})


def calls(tool, **arguments):
    return calls_together((tool, arguments))


def calls_together(*tools_and_arguments):
    blocks = [
        {"type": "tool_use", "id": f"toolu_{number}", "name": tool, "input": arguments}
        for number, (tool, arguments) in enumerate(tools_and_arguments)
    ]
    return reply(*blocks, stop_reason="tool_use")


def checks(verdict, reason="Because."):
    return says(json.dumps({"verdict": verdict, "reason": reason}))


async def ask(tools, script, question="What is our MRR?", domains=("commercial",)):
    """Return the reply and the requests that were sent to Claude. The first one picks the domain."""
    script = iter([says(json.dumps({"domains": domains})), *script])
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx2.Response(200, json=next(script))

    http_client = DefaultAsyncHttpxClient(transport=httpx2.MockTransport(respond))
    async with AsyncAnthropic(api_key="test", http_client=http_client) as claude:
        state = await build_graph(claude, tools).ainvoke({"question": question})
    assert next(script, None) is None, "not every scripted reply was used"
    return state["reply"], requests


async def test_answers_from_the_gateway_and_shows_the_evidence_to_the_checker(tools):
    script = [calls("query_metrics", metrics=["mrr"]), says(DRAFT), checks("answer")]
    answer, (_, first, second, check) = await ask(tools, script)

    assert (answer.status, answer.text) == ("answer", DRAFT)
    assert {tool["name"] for tool in first["tools"]} == {
        "open_knowledge", "list_metrics", "query_metrics", "describe_table", "run_sql",
    }  # fmt: skip
    assert "Never guess a metric definition" in first["system"]  # AGENT.md
    result = second["messages"][-1]["content"][0]
    assert result["type"] == "tool_result" and "60.50" in result["content"][0]["text"]

    assert "tools" not in check
    assert check["output_config"].keys() == {"effort", "format"}
    evidence = check["messages"][0]["content"]
    for expected in ["What is our MRR?", 'query_metrics {"metrics": ["mrr"]}', "60.50", DRAFT]:
        assert expected in evidence


async def test_only_the_picked_domain_is_loaded_and_other_files_are_opened_when_needed(tools):
    notes = "domains/commercial/tables/fct_orders.md"
    script = [calls("open_knowledge", path=notes), says(DRAFT), checks("answer")]
    _, (route, first, second, check) = await ask(tools, script)

    allowed = route["output_config"]["format"]["schema"]["properties"]["domains"]["items"]
    assert "commercial" in json.dumps(allowed)
    assert '<file path="AGENT.md">' in route["system"] and 'INDEX.md">' not in route["system"]

    assert '<file path="domains/commercial/INDEX.md">' in first["system"]
    assert "It holds every order" not in first["system"]  # table notes
    assert "It holds every order" in second["messages"][-1]["content"][0]["content"]
    assert "It holds every order" in check["messages"][0]["content"]


async def test_a_request_outside_every_domain_still_gets_a_reply(tools):
    script = [says("I only cover the marketplace."), checks("no_answer")]
    answer, requests = await ask(tools, script, "What is the weather?", domains=())
    assert answer.status == "no_answer"
    assert 'INDEX.md">' not in requests[1]["system"]


async def test_a_rejected_draft_goes_back_with_the_reason(tools):
    script = [
        says("About 60."), checks("retry", "No query was run."),
        calls("query_metrics", metrics=["mrr"]), says(DRAFT), checks("answer"),
    ]  # fmt: skip
    answer, requests = await ask(tools, script)

    assert answer.text == DRAFT
    retry = requests[3]["messages"]
    assert retry[1]["content"][0]["text"] == "About 60."  # it still sees its earlier work
    assert "No query was run." in retry[2]["content"]


async def test_a_tool_error_reaches_claude_so_it_can_correct_itself(tools):
    script = [
        calls("query_metrics", metrics=["mmr"]), calls("query_metrics", metrics=["mrr"]),
        says(DRAFT), checks("answer"),
    ]  # fmt: skip
    _, requests = await ask(tools, script)

    result = requests[2]["messages"][-1]["content"][0]
    assert result["is_error"] and "Did you mean mrr" in result["content"][0]["text"]
    assert "error: " in requests[4]["messages"][0]["content"]


async def test_gives_up_after_the_last_attempt_without_showing_the_draft(tools):
    script = [says("Maybe 70."), checks("retry", "Not backed by a query.")] * MAX_ATTEMPTS
    answer, requests = await ask(tools, script)

    assert MAX_ATTEMPTS == 5
    assert len(requests) == 11
    assert answer.status == "no_answer"
    assert "Maybe 70." not in answer.text and "Not backed by a query." in answer.text


@pytest.mark.parametrize("verdict", ["clarify", "no_answer"])
async def test_can_ask_the_user_or_say_the_data_cannot_answer(tools, verdict):
    answer, _ = await ask(tools, [says("Which do you mean?"), checks(verdict)])
    assert (answer.status, answer.text) == (verdict, "Which do you mean?")


async def test_explores_in_rounds_and_one_failed_query_does_not_lose_the_others(tools):
    by_month = {"metrics": ["mrr"], "group_by": ["subscription__started_on__month"]}
    script = [
        calls("query_metrics", metrics=["mrr"]),
        calls_together(
            ("query_metrics", by_month),
            ("run_sql", {"sql": "DROP TABLE fct_subscriptions"}),
            ("run_sql", {"sql": "SELECT count(*) AS n FROM fct_subscriptions"}),
        ),
        says(DRAFT),
        checks("answer"),
    ]
    _, requests = await ask(tools, script)

    results = requests[3]["messages"][-1]["content"]
    assert [r["tool_use_id"] for r in results] == ["toolu_0", "toolu_1", "toolu_2"]
    month, refused, count = (r["content"][0]["text"] for r in results)
    assert "2026-02-01" in month and "Only SELECT" in refused and '"rows":[[4]]' in count
    assert [r.get("is_error", False) for r in results] == [False, True, False]
    assert "2026-02-01" in requests[4]["messages"][0]["content"]  # the checker sees every round


async def test_a_rounds_calls_run_at_the_same_time_up_to_the_limit(monkeypatch):
    monkeypatch.setattr(graph_module, "MAX_PARALLEL", 2)
    pair = asyncio.Barrier(2)
    running, most = 0, 0

    @beta_async_tool
    async def slow_query(name: str) -> str:
        """Finish only once another call is running too, so calls made in turn would time out."""
        nonlocal running, most
        running += 1
        most = max(most, running)
        async with asyncio.timeout(5):
            await pair.wait()
        running -= 1
        return f"result {name}"

    together = calls_together(*(("slow_query", {"name": name}) for name in "abcd"))
    _, requests = await ask([slow_query], [together, says(DRAFT), checks("answer")])

    assert most == 2
    results = requests[2]["messages"][-1]["content"]
    assert [r["content"] for r in results] == ["result a", "result b", "result c", "result d"]


async def test_out_of_rounds_claude_must_reply_with_what_it_has(tools, monkeypatch):
    monkeypatch.setattr(graph_module, "MAX_ROUNDS", 2)
    script = [calls("list_metrics"), calls("list_metrics"), says(DRAFT), checks("answer")]
    answer, (_, first, second, last, _) = await ask(tools, script)

    assert answer.text == DRAFT
    assert "at most 2 rounds" in first["system"]
    assert [r["tool_choice"]["type"] for r in (first, second, last)] == ["auto", "auto", "none"]
    assert "You have no rounds left" in last["messages"][-1]["content"]


async def test_calls_claude_gets_wrong_come_back_as_errors(tools):
    script = [
        calls_together(("no_such_tool", {}), ("open_knowledge", {"file": "AGENT.md"})),
        says(DRAFT),
        checks("answer"),
    ]
    _, requests = await ask(tools, script)
    unknown, bad_input = requests[2]["messages"][-1]["content"]
    assert unknown["is_error"] and "no_such_tool" in unknown["content"]
    assert bad_input["is_error"] and "path" in bad_input["content"]


async def test_a_cut_off_reply_is_never_used(tools):
    cut_off = {**says("MRR is 6"), "stop_reason": "max_tokens"}
    with pytest.raises(AgentError, match="max_tokens"):
        await ask(tools, [cut_off])

    cut_off_check = {**says('{"verdict": "answer", "rea'), "stop_reason": "max_tokens"}
    with pytest.raises(AgentError, match="before finishing a decision"):
        await ask(tools, [says(DRAFT), cut_off_check])
