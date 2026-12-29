"""Questions being answered right now.

A run belongs to the server, not to the page that asked. Closing the page does not stop it, and a
page opened later can follow it from the first step.
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from uuid import UUID

from agent.errors import AgentError
from agent.integrations.web.store import INTERRUPTED, Row, Store
from agent.loop.graph import Reply
from agent.loop.history import Turn
from agent.loop.run import Step
from agent.loop.tracing import in_conversation

log = logging.getLogger(__name__)

Answer = Callable[[str, Sequence[Turn], Callable[[Step], None]], Awaitable[Reply]]
ANSWERED = {"answer", "clarify", "no_answer"}
# What went wrong is only in the server's log: it names the software behind the agent.
FAILED = [
    {"type": "text", "text": "Something went wrong, so this was not answered. Please try again."}
]


class Run:
    def __init__(self) -> None:
        self.steps: dict[str, Step] = {}  # the latest version of each, in order
        self.followers: set[asyncio.Queue[Row | None]] = set()
        self.task: asyncio.Task[None] | None = None
        self.if_cancelled: tuple[str, list] = ("stopped", [])

    def add_step(self, step: Step) -> None:
        self.steps[step["id"]] = step
        self.tell({"step": step})

    def tell(self, event: Row | None) -> None:
        for queue in self.followers:
            queue.put_nowait(event)


class Runs:
    def __init__(self, store: Store, answer: Answer):
        self.store = store
        self.answer = answer
        self.running: dict[UUID, Run] = {}

    async def start(self, question: str, conversation_id: UUID | None) -> Row:
        turn = await self.store.start_turn(question, conversation_id)
        run = self.running[turn["id"]] = Run()
        run.task = asyncio.create_task(self.work(turn, run))
        return turn

    async def work(self, turn: Row, run: Run) -> None:
        """Answer the question and save the reply, whatever happens on the way."""
        try:
            earlier = await self.store.turns(turn["conversation_id"])
            history = [each for each in earlier if each["status"] in ANSWERED]
            with in_conversation(turn["conversation_id"], turn["id"]):
                reply = await self.answer(turn["question"], history, run.add_step)
            status, blocks = reply.status, reply.blocks
        except asyncio.CancelledError:
            status, blocks = run.if_cancelled
        except AgentError as error:
            log.error("Turn %s failed: %s", turn["id"], error)
            status, blocks = "failed", FAILED
        except Exception:
            log.exception("Turn %s failed", turn["id"])
            status, blocks = "failed", FAILED
        steps = [step for step in run.steps.values() if step["status"] != "running"]
        try:
            finished = await self.store.finish_turn(turn["id"], status, blocks, steps)
            run.tell({"turn": finished})
        finally:
            del self.running[turn["id"]]
            run.tell(None)

    async def follow(self, turn_id: UUID) -> AsyncIterator[Row]:
        """Yield every step so far, then new ones as they happen, then the finished turn."""
        run = self.running.get(turn_id)
        if run is None:
            yield {"turn": await self.store.turn(turn_id)}
            return
        queue: asyncio.Queue[Row | None] = asyncio.Queue()
        for step in run.steps.values():
            queue.put_nowait({"step": step})
        run.followers.add(queue)
        try:
            while (event := await queue.get()) is not None:
                yield event
        finally:
            run.followers.discard(queue)

    async def stop(self, turn_id: UUID) -> None:
        if (run := self.running.get(turn_id)) and run.task:
            run.task.cancel()
            await asyncio.wait([run.task])

    async def stop_all(self) -> None:
        """The server is going down, which is not the user's doing."""
        for turn_id, run in list(self.running.items()):
            run.if_cancelled = ("failed", INTERRUPTED)
            await self.stop(turn_id)

    async def delete_conversation(self, conversation_id: UUID) -> None:
        for turn in await self.store.turns(conversation_id):
            await self.stop(turn["id"])
        await self.store.delete_conversation(conversation_id)
