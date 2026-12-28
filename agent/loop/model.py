"""The language model. This is the only file that knows which provider it comes from."""

import os

from langchain_core.exceptions import ModelError
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from openai import OpenAIError

from agent.errors import AgentError

DEFAULT_MODEL = "gpt-6.2-sol"
REQUEST_ERRORS = (ModelError, OpenAIError)


def create_model() -> ChatOpenAI:
    if not os.environ.get("OPENAI_API_KEY"):
        raise AgentError("No OpenAI key. Set OPENAI_API_KEY in agent/.env.")
    reasoning = {"effort": "medium"}
    # OpenAI refuses summaries to organizations it has not verified, so they can be switched off.
    # "auto" leaves most of them out.
    if (summary := os.environ.get("OPENAI_REASONING_SUMMARY") or "detailed") != "off":
        reasoning["summary"] = summary
    return ChatOpenAI(
        model=os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL,
        reasoning=reasoning,
        max_tokens=32_000,  # covers reasoning too
        store=False,  # OpenAI keeps no copy that can be looked up later
        timeout=300,
        max_retries=3,
    )


def with_effort(model: ChatOpenAI, effort: str) -> ChatOpenAI:
    return model.model_copy(update={"reasoning": {**(model.reasoning or {}), "effort": effort}})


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
