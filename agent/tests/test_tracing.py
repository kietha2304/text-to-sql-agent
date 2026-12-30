"""What is sent to Langfuse, with scripted model replies. Nothing leaves this process."""

import asyncio
import json
import time
from contextlib import asynccontextmanager
from uuid import uuid4

import pytest
from langfuse import Langfuse
from langfuse._client.resource_manager import LangfuseResourceManager
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from agent.errors import AgentError
from agent.loop import run, tracing
from agent.tests.scripted_model import Script, call, checks, cut_off, picks, reply, says
from agent.tests.test_graph import DRAFT, run_sql

QUESTION = "What was GMV?"
ANSWERED = [reply(call("run_sql", {"sql": "SELECT gmv"})), says(DRAFT), checks("answer")]
connect = tracing.langfuse
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def no_settings(monkeypatch):
    @asynccontextmanager
    async def gateway_tools(_):
        yield [run_sql]

    monkeypatch.setattr(run, "gateway_tools", gateway_tools)
    for name in tracing.SETTINGS:
        monkeypatch.delenv(name, raising=False)
    connect.cache_clear()
    yield
    LangfuseResourceManager.reset()


@pytest.fixture
def sent(monkeypatch):
    """The spans that would be sent, and the scores."""
    spans, scores = InMemorySpanExporter(), {}
    client = Langfuse(
        base_url="http://langfuse.invalid",
        public_key="pk-lf-test",
        secret_key="sk-lf-test",
        span_exporter=spans,
        tracer_provider=TracerProvider(),
    )
    monkeypatch.setattr(tracing, "langfuse", lambda: client)
    monkeypatch.setattr(
        client, "create_score", lambda **score: scores.update({score["name"]: score["value"]})
    )

    def read():
        client.flush()
        return [
            {"name": span.name, "id": span.context.span_id, "trace": span.context.trace_id, "parent": span.parent, **span.attributes}
            for span in spans.get_finished_spans()
        ]  # fmt: skip

    return read, scores


async def ask(script, question=QUESTION):
    return await run.answer(question, models=Script([picks("commercial"), *script]).models())


@pytest.mark.parametrize("missing", [*tracing.SETTINGS, None])
async def test_nothing_is_sent_unless_the_address_and_both_keys_are_set(monkeypatch, missing):
    for name in tracing.SETTINGS:
        monkeypatch.setenv(name, "" if name == missing else "http://127.0.0.1:9")
    assert (tracing.langfuse() is None) == (missing is not None)


async def test_a_trace_shows_the_question_the_work_and_the_reply(sent):
    read, scores = sent
    chat, turn = uuid4(), uuid4()
    with tracing.in_conversation(chat, turn):
        answer = await ask(ANSWERED)
    assert answer.status == "answer"
    spans = read()
    [root] = [span for span in spans if span["parent"] is None]
    assert root["name"] == "question"
    assert root["langfuse.observation.input"] == QUESTION
    assert root["langfuse.observation.output"] == DRAFT
    assert scores == {"reply": "answer", "attempts": 1}
    assert {span["trace"] for span in spans} == {root["trace"]}
    assert {span["session.id"] for span in spans} == {str(chat)}
    assert str(turn) in json.dumps(root, default=str)
    assert not [span["name"] for span in spans if span["name"].startswith("Runnable")]
    names = {span["id"]: span["name"] for span in spans}
    assert [names[span["parent"].span_id] for span in spans if span["name"] == "ChatOpenAI"] == [
        "think", "think", "check_answer",
    ]  # fmt: skip
    [picking] = [span for span in spans if span["name"] == "OpenAIDecisions"]
    assert names[picking["parent"].span_id] == "pick_domain"
    types = [span["langfuse.observation.type"] for span in spans]
    assert types.count("generation") == 3
    dates, query = [span for span in spans if span["langfuse.observation.type"] == "tool"]
    assert "newest_day" in dates["langfuse.observation.input"]
    assert "SELECT gmv" in query["langfuse.observation.input"]
    assert "30.50" in query["langfuse.observation.output"]


async def test_the_knowledge_is_only_in_the_model_calls(sent):
    read, _ = sent
    await ask(ANSWERED)
    for span in read():
        size = len(span.get("langfuse.observation.input", ""))
        assert span["langfuse.observation.type"] == "generation" or size < 5_000, span["name"]


async def test_a_failure_and_a_stop_are_marked(sent):
    read, scores = sent
    with pytest.raises(AgentError):
        await ask([cut_off("GMV was")])
    assert scores == {"reply": "failed"}
    [root] = [span for span in read() if span["parent"] is None]
    assert root["langfuse.observation.level"] == "ERROR"

    script = Script([picks("commercial")])
    asking = asyncio.create_task(run.answer(QUESTION, models=script.models()))
    await asyncio.sleep(0)
    asking.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asking
    assert scores["reply"] == "stopped"


async def test_an_answer_does_not_wait_for_a_langfuse_that_is_away(monkeypatch):
    monkeypatch.setenv("LANGFUSE_BASE_URL", "http://127.0.0.1:9")  # nothing listens there
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
    started = time.monotonic()
    answer = await ask(ANSWERED)
    assert answer.status == "answer" and time.monotonic() - started < 3
