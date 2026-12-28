"""A ChatOpenAI whose replies are scripted.

They are fed in at the HTTP level, so the requests LangChain builds are real too.
"""

import json
from collections.abc import Iterable
from itertools import count

import httpx
from langchain_openai import ChatOpenAI

ids = count(1)


def reply(*output, status="completed", **more):
    return {
        "id": f"resp_{next(ids)}",
        "object": "response",
        "created_at": 0,
        "status": status,
        "model": "gpt-6.2-sol",
        "output": list(output),
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {
            "input_tokens": 1,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens": 1,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": 2,
        },
        **more,
    }


def text(content):
    return {
        "type": "message",
        "id": f"msg_{next(ids)}",
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": content, "annotations": []}],
    }


def thought(summary):
    return {
        "type": "reasoning",
        "id": f"rs_{next(ids)}",
        "summary": [{"type": "summary_text", "text": summary}],
        "encrypted_content": "sealed",
    }


def call(tool, arguments):
    return {
        "type": "function_call",
        "id": f"fc_{next(ids)}",
        "call_id": f"call_{next(ids)}",
        "name": tool,
        "arguments": arguments if isinstance(arguments, str) else json.dumps(arguments),
        "status": "completed",
    }


def says(content):
    return reply(text(content))


def calls(tool, **arguments):
    return reply(call(tool, arguments))


def checks(verdict, reason="Because."):
    return says(json.dumps({"verdict": verdict, "reason": reason}))


def picks(*domains):
    return says(json.dumps({"domains": domains}))


def cut_off(content):
    return reply(
        text(content), status="incomplete", incomplete_details={"reason": "max_output_tokens"}
    )


class Script:
    """Plays the replies in order and keeps the requests."""

    def __init__(self, replies: Iterable[dict]):
        self.left = list(replies)
        self.requests: list[dict] = []

    def respond(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(json.loads(request.content))
        assert self.left, "the model was asked more often than scripted"
        return httpx.Response(200, json=self.left.pop(0))

    def model(self) -> ChatOpenAI:
        return ChatOpenAI(
            model="gpt-6.2-sol",
            reasoning={"effort": "medium", "summary": "auto"},
            store=False,
            api_key="test",
            max_retries=0,
            http_async_client=httpx.AsyncClient(transport=httpx.MockTransport(self.respond)),
        )
