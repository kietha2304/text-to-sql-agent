"""Earlier questions of a chat, as text the model can read."""

import json
from collections.abc import Sequence
from typing import Any

from agent.loop.display import as_text

Turn = dict[str, Any]  # a question with the reply's blocks and the steps that led to it

MAX_TURNS = 10
QUERY_TOOLS = {"query_metrics", "run_sql"}


def with_history(request: str, history: Sequence[Turn]) -> str:
    """Put the last turns in front of the request, so a follow-up such as "and by market?" works."""
    if not history:
        return request
    turns = "\n\n".join(describe(turn) for turn in history[-MAX_TURNS:])
    return f"<conversation>\n{turns}\n</conversation>\n\n{request}"


def describe(turn: Turn) -> str:
    queries = [
        f"{step['tool']} {json.dumps(step['input'], ensure_ascii=False)}"
        for step in turn["steps"]
        if step["type"] == "call" and step["tool"] in QUERY_TOOLS and step["status"] == "done"
    ]
    return (
        f"<user>\n{turn['question']}\n</user>\n"
        f"<you>\n{as_text(turn['blocks'])}\n</you>\n"
        f"<queries_you_ran>\n{chr(10).join(queries) or 'None'}\n</queries_you_ran>"
    )
