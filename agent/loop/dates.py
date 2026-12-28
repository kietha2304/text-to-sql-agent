"""Which days the data covers. "Last month" and "today" depend on it, so every request needs it."""

import datetime
from collections.abc import Sequence

from langchain_core.tools import BaseTool, ToolException

QUERY = "SELECT MIN(order_date) AS first_day, MAX(order_date) AS newest_day FROM fct_orders"


async def read_dates(gateway_tools: Sequence[BaseTool]) -> str:
    """Say it in a few lines for the model. If this is empty, the model looks the dates up itself."""
    run_sql = next((tool for tool in gateway_tools if tool.name == "run_sql"), None)
    if run_sql is None:
        return ""
    call = {"type": "tool_call", "id": "dates", "name": run_sql.name, "args": {"sql": QUERY}}
    try:
        [[first, newest]] = (await run_sql.ainvoke(call)).artifact["rows"]
    except ToolException:
        return ""
    if newest is None:
        return ""
    return describe(
        datetime.date.fromisoformat(first[:10]), datetime.date.fromisoformat(newest[:10])
    )


def describe(first: datetime.date, newest: datetime.date) -> str:
    full_day = newest - datetime.timedelta(days=1)
    full_month = newest.replace(day=1) - datetime.timedelta(days=1)
    return (
        f"<dates>\nThe data was just queried for its dates: orders run from {first} to {newest}. "
        f"Treat {newest:%A} {newest} as today. That day and its month are still running, so the "
        f"last full day is {full_day} and the last full month is {full_month:%B %Y}.\n</dates>"
    )
