"""Answer one question, start to finish. The terminal and the web chat both use this."""

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from langchain_openai import ChatOpenAI

from agent.errors import AgentError
from agent.loop.gateway import ENV_FILE, gateway_tools
from agent.loop.graph import Reply, build_graph
from agent.loop.history import Turn
from agent.loop.knowledge import KNOWLEDGE
from agent.loop.model import REQUEST_ERRORS, create_model
from agent.loop.tracing import trace_question

Step = dict[str, Any]  # sent when it starts and again, with the same id, when it is done


async def answer(
    question: str,
    history: Sequence[Turn] = (),
    on_step: Callable[[Step], None] = lambda step: None,
    env_file: Path = ENV_FILE,
    model: ChatOpenAI | None = None,
    knowledge: Path = KNOWLEDGE,
) -> Reply:
    model = model or create_model()
    state: dict[str, Any] = {}
    with trace_question(question) as trace:
        try:
            # Each question has its own gateway. It starts in about a second, reads the latest tables
            # and metrics, and one that stops takes nothing else with it.
            async with gateway_tools(env_file) as tools:
                stream = build_graph(model, tools, knowledge).astream(
                    {"question": question, "history": history},
                    {"callbacks": trace.callbacks},
                    stream_mode=["custom", "values"],
                )
                async for kind, data in stream:
                    if kind == "custom":
                        on_step(data)
                    else:
                        state = data
        except REQUEST_ERRORS as error:
            raise AgentError(f"OpenAI did not answer: {error}") from error
        trace.answered(state["reply"], state["attempts"])
        return state["reply"]
