"""The language models. This is the only file that knows which provider they come from."""

import os
import warnings
from collections.abc import Sequence
from typing import Any, NamedTuple

from langchain_core._api import LangChainBetaWarning
from langchain_core.exceptions import ModelError
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from langchain_openai.decisions import OpenAIDecisions, Predicate
from openai import OpenAIError

from agent.errors import AgentError

MODEL = "gpt-6.2-sol"
CHECKER_MODEL = "gpt-6-luna"
ROUTER_MODEL = "gpt-6-luna"  # the only one that OpenAI's Decisions API has
TIMEOUT = 300
RETRIES = 3
REQUEST_ERRORS = (ModelError, OpenAIError)
MARK = {"prompt_cache_breakpoint": {"mode": "explicit"}}


class Models(NamedTuple):
    """Each step has the cheapest one that does it well. evals/ and agent/README.md say how well."""

    router: OpenAIDecisions  # says yes or no to each domain, and writes nothing
    analyst: ChatOpenAI
    checkers: Sequence[ChatOpenAI]  # the cheapest first. The next one only reads what it rejects


def create_models() -> Models:
    if not os.environ.get("OPENAI_API_KEY"):
        raise AgentError("No OpenAI key. Set OPENAI_API_KEY in agent/.env.")
    best = create_model(os.environ.get("OPENAI_MODEL") or MODEL)
    # It finds more mistakes with more thinking, and at its price that costs next to nothing.
    cheap = create_model(os.environ.get("OPENAI_CHECKER_MODEL") or CHECKER_MODEL, effort="high")
    # OpenAI's side of it is final. What may still change is LangChain's, and uv.lock pins that.
    with warnings.catch_warnings(action="ignore", category=LangChainBetaWarning):
        router = OpenAIDecisions(model=ROUTER_MODEL, timeout=TIMEOUT, max_retries=RETRIES)
    return Models(
        router=router,
        analyst=best,
        checkers=[for_decision(cheap), for_decision(best)],
    )


def create_model(name: str, effort: str = "medium") -> ChatOpenAI:
    reasoning = {"effort": effort}
    # OpenAI refuses summaries to organizations it has not verified, so they can be switched off.
    # "auto" leaves most of them out.
    if (summary := os.environ.get("OPENAI_REASONING_SUMMARY") or "detailed") != "off":
        reasoning["summary"] = summary
    return ChatOpenAI(
        model=name,
        reasoning=reasoning,
        max_tokens=32_000,  # covers reasoning too
        store=False,  # OpenAI keeps no copy that can be looked up later
        timeout=TIMEOUT,
        max_retries=RETRIES,
    )


def for_decision(model: ChatOpenAI) -> ChatOpenAI:
    """For one short request. What follows the last mark is read only once, so it is not kept."""
    return model.model_copy(update={"prompt_cache_options": {"mode": "explicit"}})


async def which_are_true(router: OpenAIDecisions, text: str, claims: dict[str, str]) -> list[str]:
    """Judge claims about a text, each on its own. Return the names of the likely ones."""
    questions = {name: Predicate(instructions=claim) for name, claim in claims.items()}
    answer = await router.ainvoke({"input": text, "questions": questions})
    return sorted(name for name, said in answer.predicates.items() if said.probability >= 0.5)


def in_parts(parts: Sequence[str]) -> list[str | dict[str, Any]]:
    """The text of a message, in parts. All but the last are the start of later requests too.

    OpenAI keeps what comes before a mark for half an hour after its last use. A request that starts
    with exactly the same text, in any chat, then pays a twentieth of the price for it. So the parts
    go from what changes least to what changes most. The tools, with their descriptions, come before
    all of them: they are kept too, as long as they and their order are the same in every request.
    """
    *shared, own = parts
    return [
        *({"type": "text", "text": part, **MARK} for part in shared),
        {"type": "text", "text": own},
    ]


def read_reasoning(message: AIMessage) -> str:
    """What the model says about its thinking: summaries, and notes written next to tool calls."""
    parts = [b.get("reasoning", "") for b in message.content_blocks if b["type"] == "reasoning"]
    if message.tool_calls:
        parts += [b["text"] for b in message.content_blocks if b["type"] == "text"]
    return "\n\n".join(part.strip() for part in parts if part.strip())


def read_reply(message: AIMessage) -> str:
    """The message's final text, or an error if the model was cut off or refused."""
    reason = message.response_metadata.get("normalized_finish_reason")
    if reason != "stop":
        raise AgentError(f"The model stopped before finishing: {reason}.")
    text = "\n\n".join(
        block["text"]
        for block in message.content
        if block["type"] == "text" and block.get("phase") != "commentary"
    ).strip()
    if not text:
        raise AgentError("The model sent an empty reply.")
    return text
