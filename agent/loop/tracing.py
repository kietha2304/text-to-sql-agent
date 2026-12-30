"""Send what the agent did to Langfuse, where a person can look at it later.

It is on when the address and both keys are set. An answer never depends on it: traces are sent in
the background, and when Langfuse is away, all that is lost is the trace.

A trace holds the question, the instructions, every query with its result, and the reply. It is for
the people who build the agent, so nothing about it belongs in what the user sees.
"""

import asyncio
import os
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from functools import cache
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langfuse import Langfuse, propagate_attributes
from langfuse.langchain import CallbackHandler

from agent.loop.display import as_text
from agent.loop.graph import Reply

SETTINGS = ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
# Every step gets these from the one before. The model calls inside a step show them in full.
CARRIED_ALONG = {"knowledge", "request", "messages", "history", "earlier"}


@cache
def langfuse() -> Langfuse | None:
    """The connection, or nothing if a setting is missing.

    All three are needed because, without an address, the library sends everything to Langfuse's
    own cloud.
    """
    address, public_key, secret_key = (os.environ.get(name) for name in SETTINGS)
    if not (address and public_key and secret_key):
        return None
    return Langfuse(base_url=address, public_key=public_key, secret_key=secret_key)


def in_conversation(conversation_id: UUID, turn_id: UUID | None = None) -> AbstractContextManager:
    """Put the traces made inside in one Langfuse session, so that a chat can be read in order."""
    if langfuse() is None:
        return nullcontext()
    return propagate_attributes(
        session_id=str(conversation_id), metadata={"turn": str(turn_id)} if turn_id else None
    )


class Trace:
    """One question. Without Langfuse it does nothing."""

    def __init__(self, observation: Any = None):
        self.observation = observation
        self.callbacks: list[BaseCallbackHandler] = [Steps()] if observation else []

    def answered(self, reply: Reply, attempts: int) -> None:
        if self.observation:
            self.observation.update(output=as_text(reply.blocks))
            self.observation.score_trace(name="attempts", value=attempts, data_type="NUMERIC")
            self.score(reply.status)

    def ended(self, status: str, level: str, reason: str) -> None:
        self.observation.update(level=level, status_message=reason)
        self.score(status)

    def score(self, status: str) -> None:
        # A score, so that Langfuse can filter on it and draw it over time.
        self.observation.score_trace(name="reply", value=status, data_type="CATEGORICAL")


@contextmanager
def trace_question(question: str) -> Iterator[Trace]:
    client = langfuse()
    if client is None:
        yield Trace()
        return
    with (
        propagate_attributes(trace_name="question"),
        client.start_as_current_observation(
            name="question", as_type="agent", input=question
        ) as observation,
    ):
        trace = Trace(observation)
        try:
            yield trace
        except asyncio.CancelledError:
            trace.ended("stopped", "WARNING", "Stopped before the reply.")
            raise
        except Exception as error:
            trace.ended("failed", "ERROR", str(error))
            raise


class Steps(CallbackHandler):
    """Records the steps of the graph, the model calls and the tool calls.

    LangChain wraps a model call that returns JSON in about eight helpers of its own. They are left
    out, and what is inside them goes to the step around them.
    """

    def __init__(self) -> None:
        super().__init__()
        self.helpers: dict[UUID, UUID | None] = {}  # and the step around each

    def on_chain_start(
        self, serialized: Any, inputs: Any, *, run_id: UUID, parent_run_id: UUID | None = None, **more: Any
    ) -> Any:  # fmt: skip
        parent = self.helpers.get(parent_run_id, parent_run_id)
        if str(more.get("name")).startswith("Runnable"):
            self.helpers[run_id] = parent
            return None
        return super().on_chain_start(
            serialized, without_carried(inputs), run_id=run_id, parent_run_id=parent, **more
        )

    def on_chat_model_start(
        self, serialized: Any, messages: Any, *, run_id: UUID, parent_run_id: UUID | None = None, **more: Any
    ) -> Any:  # fmt: skip
        parent = self.helpers.get(parent_run_id, parent_run_id)
        return super().on_chat_model_start(
            serialized, messages, run_id=run_id, parent_run_id=parent, **more
        )

    def on_chain_end(self, outputs: Any, *, run_id: UUID, **more: Any) -> Any:
        if run_id in self.helpers:
            del self.helpers[run_id]
            return None
        return super().on_chain_end(without_carried(outputs), run_id=run_id, **more)

    def on_chain_error(self, error: BaseException, *, run_id: UUID, **more: Any) -> Any:
        if run_id in self.helpers:
            del self.helpers[run_id]
            return None
        return super().on_chain_error(error, run_id=run_id, **more)


def without_carried(state: Any) -> Any:
    if not isinstance(state, dict):
        return state
    return {key: value for key, value in state.items() if key not in CARRIED_ALONG}
