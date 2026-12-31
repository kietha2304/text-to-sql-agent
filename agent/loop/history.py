"""Earlier questions of a chat: as text the model can read, and as results it can use again.

A result found once does not have to be queried again. Each one gets an id that says which question
it came from, such as t2r3 for result r3 of the second. It can be used for two hours, unless the
knowledge changes. After that, only the text of the earlier replies is left.
"""

import datetime
import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from agent.loop.display import Artifact, as_text, is_display, rows_as_text
from agent.loop.prompts import enclose

Turn = dict[str, Any]  # a question with the reply's blocks and the steps that led to it

MAX_TURNS = 10  # each one is read again with every question, so more of them cost more
# The oldest are left out this many at a time. Left out one by one, the conversation would start with
# another turn each time, and then all of it costs the full price: see in_parts in model.py.
DROPPED_TURNS = 5
MAX_ROWS = 1000  # of all earlier results together, the newest first: each is read again every time
MAX_AGE = datetime.timedelta(hours=2)  # the data is loaded at most that often
QUERY_TOOLS = {"query_metrics", "run_sql"}


def with_history(
    request: str, history: Sequence[Turn], earlier: Sequence[Artifact] = (), max_rows: int = 20
) -> list[str]:
    """Put the last turns in front of the request, so a follow-up such as "and by market?" works.

    Each turn is a part of its own, which stays the same in the next questions of the chat. What is
    in `earlier` comes with its id and all of its rows. Other charts and tables come without an id
    and with `max_rows` at most.
    """
    if not history:
        return [request]
    known = {artifact["id"]: artifact for artifact in earlier}
    turns = [describe(number, turn, known, max_rows) for number, turn in last_turns(history)]
    return [*enclose("<conversation>\n", turns), f"\n</conversation>\n\n{request}"]


def reusable(history: Sequence[Turn], version: str, now: datetime.datetime) -> list[Artifact]:
    """The results, charts and tables of the last turns that are not out of date."""
    found: dict[str, Artifact] = {}
    rows = 0
    for number, turn in reversed(last_turns(history)):
        if not is_current(turn, version, now):
            continue
        for step in queries(turn):
            result = step.get("result")
            # A long result was saved only in part, and a part could be taken for the whole.
            if not result or len(result["rows"]) < result["row_count"]:
                continue
            if rows + len(result["rows"]) <= MAX_ROWS:
                rows += len(result["rows"])
                name = in_turn(number, result["id"])
                found[name] = {**result, "id": name}
        for block in filter(is_display, turn["blocks"]):
            name = in_turn(number, block["id"])
            if not is_current(history[turn_of(name) - 1], version, now):
                continue  # this turn showed it again, but it was found long before
            found[name] = {**block, "id": name, "result": in_turn(number, block["result"])}
    return list(found.values())


def last_turns(history: Sequence[Turn]) -> list[tuple[int, Turn]]:
    """With their number in the whole chat, so that an id means the same in every later question."""
    too_many = max(0, len(history) - MAX_TURNS)
    left_out = math.ceil(too_many / DROPPED_TURNS) * DROPPED_TURNS
    return list(enumerate(history, 1))[left_out:]


def in_turn(number: int, name: str) -> str:
    """r3 of turn 2 is t2r3. What turn 2 took from turn 1 is already called t1r3."""
    return name if name.startswith("t") else f"t{number}{name}"


def turn_of(name: str) -> int:
    return int(re.match(r"t(\d+)", name)[1])


def is_current(turn: Turn, version: str, now: datetime.datetime) -> bool:
    """Found with the same knowledge, and not long ago."""
    route = next((step for step in turn["steps"] if step["type"] == "route"), {})
    if route.get("version") != version or "at" not in route:
        return False
    return now - datetime.datetime.fromisoformat(route["at"]) < MAX_AGE


def queries(turn: Turn) -> list[dict[str, Any]]:
    return [
        step
        for step in turn["steps"]
        if step["type"] == "call" and step["tool"] in QUERY_TOOLS and step["status"] == "done"
    ]


def describe(number: int, turn: Turn, known: Mapping[str, Artifact], max_rows: int) -> str:
    ran = []
    for step in queries(turn):
        ran.append(f"{step['tool']} {json.dumps(step['input'], ensure_ascii=False)}")
        if result := step.get("result") and known.get(in_turn(number, step["result"]["id"])):
            ran.append(f"Result {result['id']}:\n{rows_as_text(result)}")
    reply = "\n\n".join(describe_block(number, block, known, max_rows) for block in turn["blocks"])
    return (
        f"<user>\n{turn['question']}\n</user>\n"
        f"<you>\n{reply}\n</you>\n"
        f"<queries_you_ran>\n{chr(10).join(ran) or 'None'}\n</queries_you_ran>"
    )


def describe_block(
    number: int, block: Artifact, known: Mapping[str, Artifact], max_rows: int
) -> str:
    display = is_display(block) and known.get(in_turn(number, block.get("id", "")))
    if not display:
        return as_text([block], max_rows)
    heading = f"[{display['type']} {display['id']}: {display['title']}]"
    if display["result"] in known:  # its rows are there already
        return f"{heading} from result {display['result']}"
    return f"{heading}\n{rows_as_text(display, max_rows)}"
