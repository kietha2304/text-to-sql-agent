"""Charts and tables for the reply.

The model picks a query result and says how to show it. The numbers are always copied from that
result, so a chart or table cannot show a figure the gateway did not return.
"""

import re
from collections.abc import Collection, Iterable
from typing import Annotated, Any, Literal

import altair
from jsonschema import ValidationError
from langchain.tools import ToolRuntime
from langchain_core.messages import AnyMessage, ToolMessage
from langchain_core.tools import ToolException, tool
from pydantic import BaseModel, Field

Artifact = dict[str, Any]

# Parts of a chart that the page decides: the data, the heading and the look.
SET_BY_THE_PAGE = {"$schema", "data", "datasets", "title", "background", "config", "usermeta"}
# These could make the browser fetch something, or bring in numbers that are not from the result.
NOT_ALLOWED = {"data", "datasets", "url", "href", "usermeta"}
MAX_COLOURS = 6  # the page has no more that can be told apart
NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?")
PLACEHOLDER = re.compile(r"[ \t]*\[\[(d\d+)\]\][ \t]*")

ResultId = Annotated[str, Field(description="Id of a query result, such as r3")]
Title = Annotated[str, Field(description="Short heading that says what is shown, with the unit")]


class TableColumn(BaseModel):
    column: str = Field(description="Column of the result")
    label: str = Field(description="Heading in plain words")
    format: Literal["text", "integer", "decimal", "usd", "percent", "date", "month"] = Field(
        "text", description="percent expects a fraction: 0.05 shows as 5.0%"
    )


@tool(response_format="content_and_artifact")
def show_chart(
    result: ResultId,
    title: Title,
    spec: Annotated[
        dict[str, Any],
        Field(description="Vega-Lite 6 specification without data, title or config"),
    ],
    runtime: ToolRuntime,
) -> tuple[str, Artifact]:
    """Draw a chart from a query result: any chart Vega-Lite can describe.

    Fields are the result's column names. Give every field a "title" in plain words, and the axis or
    legend of a number a "format" such as "$,.0f", "$.3~s" or ".1%". Dates are type temporal, and
    bars over time also need a timeUnit, such as yearmonth. The page sets the data, colours, fonts
    and width, and shows the values on hover. Leave out "height" unless the chart needs a special
    one.
    """
    found = find_result(runtime.state["messages"], result)
    spec = {key: value for key, value in spec.items() if key not in SET_BY_THE_PAGE}
    check_spec(spec, found["columns"])
    check_colours(spec, found)
    return "", {
        "type": "chart",
        "title": title,
        "spec": spec,
        **numbers_as_numbers(found, names(spec)),
    }


@tool(response_format="content_and_artifact")
def show_table(
    result: ResultId,
    title: Title,
    columns: Annotated[list[TableColumn], Field(min_length=1, description="In order")],
    runtime: ToolRuntime,
) -> tuple[str, Artifact]:
    """Show a query result as a table, with the columns, headings and number formats you choose."""
    found = find_result(runtime.state["messages"], result)
    for column in columns:
        if column.column not in found["columns"]:
            raise unknown_column(column.column, found["columns"])
    shown = [column.model_dump() for column in columns]
    text = {column.column for column in columns if column.format in {"text", "date", "month"}}
    return "", {"type": "table", "title": title, "shown": shown, **numbers_as_numbers(found, text)}


def is_query_result(artifact: Any) -> bool:
    return isinstance(artifact, dict) and "rows" in artifact and "type" not in artifact


def is_display(artifact: Any) -> bool:
    return isinstance(artifact, dict) and artifact.get("type") in {"chart", "table"}


def artifacts(messages: Iterable[AnyMessage]) -> list[Artifact]:
    """Every query result and display so far. graph.py gives each one its id."""
    found = [message.artifact for message in messages if isinstance(message, ToolMessage)]
    return [artifact for artifact in found if is_query_result(artifact) or is_display(artifact)]


def find_result(messages: Iterable[AnyMessage], result_id: str) -> Artifact:
    results = {found["id"]: found for found in artifacts(messages) if is_query_result(found)}
    if result_id not in results:
        raise ToolException(
            f"There is no result {result_id!r}. Results: {', '.join(results) or 'none yet'}."
        )
    if not results[result_id]["rows"]:
        raise ToolException(f"Result {result_id} has no rows, so there is nothing to show.")
    return results[result_id]


def unknown_column(name: str, columns: list[str]) -> ToolException:
    return ToolException(f"The result has no column {name!r}. It has: {', '.join(columns)}.")


def check_spec(spec: dict[str, Any], columns: list[str]) -> None:
    """Refuse a chart that would not draw, with an error the model can act on."""
    fields: set[str] = set()
    created: set[str] = set()  # by the chart's own transforms
    keys: set[str] = set()

    def walk(part: Any) -> None:
        if isinstance(part, list):
            for item in part:
                walk(item)
        elif isinstance(part, dict):
            for key, value in part.items():
                keys.add(key)
                if key == "field" and isinstance(value, str):
                    fields.add(value.replace("\\", ""))
                elif key == "as":
                    created.update([value] if isinstance(value, str) else value)
                walk(value)

    walk(spec)
    if refused := sorted(keys & NOT_ALLOWED):
        raise ToolException(f"Leave out {', '.join(refused)}: a chart shows one query result.")
    if "fold" in keys:
        created |= {"key", "value"}
    # A pivot turns values into columns, so its names are not known here.
    unknown = [] if "pivot" in keys else sorted(fields - created - set(columns))
    if unknown:
        raise unknown_column(unknown[0], columns)
    try:
        altair.Chart.from_dict({**spec, "data": {"name": "rows"}})
    except ValidationError as error:
        raise ToolException(
            f"Not a valid Vega-Lite specification. At {error.json_path}, "
            f"{str(error.instance)[:200]} does not fit: {error.message[:300]}"
        ) from None


def check_colours(part: Any, result: Artifact) -> None:
    """Refuse more groups than there are colours. The page would have to use a colour twice."""
    if isinstance(part, list):
        for item in part:
            check_colours(item, result)
    elif isinstance(part, dict):
        for channel in ("color", "fill", "stroke"):
            shown = part.get(channel)
            if not isinstance(shown, dict) or shown.get("type") != "nominal":
                continue
            if shown.get("field") in result["columns"]:
                position = result["columns"].index(shown["field"])
                groups = len({row[position] for row in result["rows"]})
                if groups > MAX_COLOURS:
                    raise ToolException(
                        f"{shown['field']} has {groups} values and there are {MAX_COLOURS} colours. "
                        "Use one colour if an axis already names them. Otherwise keep the largest "
                        "and add up the rest in the query, or use small panels."
                    )
        for value in part.values():
            check_colours(value, result)


def names(spec: Any) -> set[str]:
    """Columns a chart uses only as names. Campaign 10.10 must not become the number 10.1."""
    used: dict[bool, set[str]] = {True: set(), False: set()}

    def walk(part: Any) -> None:
        if isinstance(part, dict):
            if isinstance(part.get("field"), str) and "type" in part:
                used[part["type"] in {"nominal", "ordinal"}].add(part["field"])
            part = list(part.values())
        if isinstance(part, list):
            for item in part:
                walk(item)

    walk(spec)
    return used[True] - used[False]


def numbers_as_numbers(result: Artifact, text: Collection[str]) -> Artifact:
    """The gateway sends exact decimals as text. Charts and tables need numbers, except in `text`."""
    rows = [list(row) for row in result["rows"]]
    for position, column in enumerate(result["columns"]):
        if column in text:
            continue
        values = [row[position] for row in rows if row[position] is not None]
        if values and all(isinstance(v, str) and NUMBER.fullmatch(v) for v in values):
            for row in rows:
                row[position] = None if row[position] is None else float(row[position])
    return {"columns": result["columns"], "rows": rows, "truncated": result["truncated"]}


def missing_displays(draft: str, displays: list[Artifact]) -> list[str]:
    known = {display["id"] for display in displays}
    return [name for name in PLACEHOLDER.findall(draft) if name not in known]


def split_reply(draft: str, displays: list[Artifact]) -> list[Artifact]:
    """Turn "text [[d3]] text" into a text block, that display, and another text block."""
    by_id = {display["id"]: display for display in displays}
    blocks: list[Artifact] = []
    for number, part in enumerate(PLACEHOLDER.split(draft)):
        if number % 2:
            blocks.append(by_id[part])
        elif part.strip():
            blocks.append({"type": "text", "text": part.strip()})
    return blocks


def as_text(blocks: list[Artifact], max_rows: int = 20) -> str:
    """The reply without a screen: for the terminal, and for the model to read back later."""
    return "\n\n".join(
        block["text"] if block["type"] == "text" else display_as_text(block, max_rows)
        for block in blocks
    )


def display_as_text(display: Artifact, max_rows: int) -> str:
    columns, rows = display["columns"], display["rows"]
    lines = [" | ".join(columns)]
    lines += [" | ".join("" if v is None else str(v) for v in row) for row in rows[:max_rows]]
    if len(rows) > max_rows:
        lines.append(f"... and {len(rows) - max_rows} more rows")
    return "\n".join([f"[{display['type']}: {display['title']}]", *lines])
