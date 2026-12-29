"""Which days the data covers. "Last month" and "today" depend on it, so every request needs it.

The same query tells whether the data was loaded again since an earlier question. A load can leave
the newest day as it was, but it brings new orders, so they are counted too.
"""

import datetime
from collections.abc import Sequence

from langchain_core.tools import BaseTool, ToolException

QUERY = (
    "SELECT MIN(order_date) AS first_day, MAX(order_date) AS newest_day, COUNT(*) AS orders "
    "FROM fct_orders"
)


async def read_dates(gateway_tools: Sequence[BaseTool]) -> tuple[str, str]:
    """Return a few lines about the dates for the model, and a mark that changes with every load.

    If both are empty, the model looks the dates up itself and uses no earlier results.
    """
    run_sql = next((tool for tool in gateway_tools if tool.name == "run_sql"), None)
    if run_sql is None:
        return "", ""
    call = {"type": "tool_call", "id": "dates", "name": run_sql.name, "args": {"sql": QUERY}}
    try:
        [[first, newest, orders]] = (await run_sql.ainvoke(call)).artifact["rows"]
    except ToolException:
        return "", ""
    if newest is None:
        return "", ""
    dates = describe(
        datetime.date.fromisoformat(first[:10]), datetime.date.fromisoformat(newest[:10])
    )
    return dates, f"{first} {newest} {orders}"


def describe(first: datetime.date, newest: datetime.date) -> str:
    full_day = newest - datetime.timedelta(days=1)
    full_month = newest.replace(day=1) - datetime.timedelta(days=1)
    return (
        f"<dates>\nThe data was just queried for its dates: orders run from {first} to {newest}. "
        f"Treat {newest:%A} {newest} as today. That day and its month are still running, so the "
        f"last full day is {full_day} and the last full month is {full_month:%B %Y}.\n</dates>"
    )
