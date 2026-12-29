"""The web chat and its history, with a stand-in for the agent.

Needs a throwaway Postgres, whose address is in CHAT_TEST_DATABASE_URL. Its tables are dropped.
"""

import asyncio
import json
import os

import httpx
import psycopg
import pytest

from agent.errors import AgentError
from agent.integrations.web.app import create_app
from agent.loop.graph import Reply

URL = os.environ.get("CHAT_TEST_DATABASE_URL", "")
pytestmark = [
    pytest.mark.anyio,
    pytest.mark.skipif(not URL, reason="CHAT_TEST_DATABASE_URL is not set"),
]


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def empty_database():
    with psycopg.connect(URL) as connection:
        connection.execute("DROP TABLE IF EXISTS turns, conversations")


class Agent:
    """Reports a step, then waits until it may finish."""

    def __init__(self):
        self.may_finish = asyncio.Event()
        self.histories = []

    async def __call__(self, question, history, on_step):
        self.histories.append([turn["question"] for turn in history])
        on_step({"id": "route", "type": "route", "status": "running"})
        on_step({"id": "route", "type": "route", "status": "done", "domains": ["ads"]})
        on_step({"id": "think-1", "type": "thinking", "status": "running"})
        await self.may_finish.wait()
        if question == "fail":
            raise AgentError("No OpenAI key.")
        return Reply(status="answer", blocks=[{"type": "text", "text": f"Re: {question}"}])


class Browser:
    def __init__(self, app):
        transport = httpx.ASGITransport(app=app)
        self.http = httpx.AsyncClient(transport=transport, base_url="http://localhost")

    async def ask(self, question, conversation_id=None):
        body = {"question": question, "conversation_id": conversation_id}
        return await self.http.post("/api/turns", json=body)

    async def follow(self, turn):
        response = await self.http.get(f"/api/turns/{turn['id']}/events")
        return [
            json.loads(line.removeprefix("data: ")) for line in response.text.split("\n\n") if line
        ]

    async def open(self, turn):
        response = await self.http.get(f"/api/conversations/{turn['conversation_id']}")
        return response.json()["turns"]


async def test_a_chat_is_answered_followed_and_kept_after_a_restart():
    agent = Agent()
    app = create_app(URL, agent)
    async with app.router.lifespan_context(app):
        browser = Browser(app)
        first = (await browser.ask("  What was\nGMV?  ")).json()
        assert (await browser.ask("And now?", first["conversation_id"])).status_code == 409
        following = [asyncio.create_task(browser.follow(first)) for _ in range(2)]  # two windows
        await asyncio.sleep(0.05)
        agent.may_finish.set()
        for events in await asyncio.gather(*following):
            assert events[0] == {
                "step": {"id": "route", "type": "route", "status": "done", "domains": ["ads"]}
            }
            assert events[-1]["turn"]["blocks"] == [{"type": "text", "text": "Re: What was\nGMV?"}]

        failed = (await browser.ask("fail", first["conversation_id"])).json()
        turn = (await browser.follow(failed))[-1]["turn"]
        assert turn["status"] == "failed" and "OpenAI" not in turn["blocks"][0]["text"]
        second = (await browser.ask("And by market?", first["conversation_id"])).json()
        await browser.follow(second)
        assert agent.histories == [[], ["What was\nGMV?"], ["What was\nGMV?"]]  # not the failed one

    app = create_app(URL, agent)
    async with app.router.lifespan_context(app):
        browser = Browser(app)
        assert [
            chat["title"] for chat in (await browser.http.get("/api/conversations")).json()
        ] == ["What was GMV?"]
        turns = await browser.open(first)
        assert [turn["status"] for turn in turns] == ["answer", "failed", "answer"]
        assert [step["id"] for step in turns[0]["steps"]] == ["route"]  # not the unfinished one


async def test_stopping_deleting_and_a_server_that_went_away():
    app = create_app(URL, Agent())  # never finishes by itself
    async with app.router.lifespan_context(app):
        browser = Browser(app)
        stopped = (await browser.ask("One")).json()
        await asyncio.sleep(0.05)
        await browser.http.post(f"/api/turns/{stopped['id']}/stop")
        assert (await browser.open(stopped))[0]["status"] == "stopped"

        running = (await browser.ask("Two")).json()
        deleted = await browser.http.delete(f"/api/conversations/{running['conversation_id']}")
        assert deleted.status_code == 204
        for path in [
            f"conversations/{running['conversation_id']}",
            f"turns/{running['id']}/events",
        ]:
            assert (await browser.http.get(f"/api/{path}")).status_code == 404
        assert (await browser.ask("Three", running["conversation_id"])).status_code == 404

        running = (await browser.ask("Four")).json()
        await asyncio.sleep(0.05)  # and now the server is told to stop

    with psycopg.connect(URL) as connection:  # as if it had been killed during the first one
        connection.execute("UPDATE turns SET status = 'running' WHERE id = %s", [stopped["id"]])
    app = create_app(URL, Agent())
    async with app.router.lifespan_context(app):
        for turn in (stopped, running):
            [found] = await Browser(app).open(turn)
            assert found["status"] == "failed" and "ask again" in found["blocks"][0]["text"]


async def test_only_this_computer_is_served_and_the_page_cannot_send_data_out():
    app = create_app(URL, Agent())
    async with app.router.lifespan_context(app):
        browser = Browser(app)
        elsewhere = await browser.http.get("/api/conversations", headers={"Host": "evil.example"})
        assert elsewhere.status_code == 400
        policy = (await browser.http.get("/")).headers["Content-Security-Policy"]
        assert "default-src 'none'" in policy and "connect-src 'self'" in policy
