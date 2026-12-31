"""The MCP server: names and describes the tools, then hands each call to tools/."""

import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from gateway.config import Settings
from gateway.errors import ConfigError, GatewayError
from gateway.pipeline import Gateway, QueryResult
from gateway.tools import metrics as metric_tools
from gateway.tools import tables as table_tools
from gateway.tools.metrics import Filter, MetricInfo
from gateway.tools.tables import TableInfo

INSTRUCTIONS = """Read-only access to analytics data.
Prefer metrics: list_metrics, then query_metrics. If no metric fits, use describe_table
and then run_sql."""
ONE_ACCOUNT = " Results are already limited to the user's account."

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)


@contextmanager
def readable_errors() -> Iterator[None]:
    """Send GatewayError messages to the model. Other errors stay in the server log."""
    try:
        yield
    except GatewayError as error:
        raise ToolError(str(error)) from error


def create_server(gateway: Gateway) -> MCPServer:
    instructions = INSTRUCTIONS + (ONE_ACCOUNT if gateway.account else "")
    server = MCPServer("analytics-gateway", instructions=instructions)

    @server.tool(annotations=READ_ONLY)
    def list_metrics(
        search: Annotated[str | None, Field(description="Words to look for")] = None,
    ) -> list[MetricInfo]:
        """List the defined business metrics. Search to see what the best matches can be grouped by."""
        return metric_tools.list_metrics(gateway, search)

    @server.tool(annotations=READ_ONLY)
    def query_metrics(
        metrics: Annotated[list[str], Field(min_length=1, description="Metric names")],
        group_by: Annotated[
            list[str] | None,
            Field(
                description="Dimensions. Time dimensions can end in __day, __week, __month, "
                "__quarter or __year, such as subscription__started_on__month"
            ),
        ] = None,
        filters: Annotated[list[Filter] | None, Field(description="All must match")] = None,
        order_by: Annotated[
            list[str] | None,
            Field(description="Requested metrics or dimensions. Start with - for descending"),
        ] = None,
        limit: Annotated[int | None, Field(ge=1)] = None,
    ) -> QueryResult:
        """Get metric values using their official definitions. Prefer this over run_sql."""
        with readable_errors():
            return metric_tools.query_metrics(gateway, metrics, group_by, filters, order_by, limit)

    @server.tool(
        annotations=READ_ONLY,
        description=(
            "Show a table's columns, types and descriptions. Use before run_sql. "
            f"Tables: {', '.join(sorted(gateway.catalog.tables))}."
        ),
    )
    def describe_table(table: str) -> TableInfo:
        with readable_errors():
            return table_tools.describe_table(gateway, table)

    @server.tool(
        annotations=READ_ONLY,
        description=(
            f"Run one {gateway.engine.dialect} SELECT statement, for questions no metric covers. "
            f"Returns up to {gateway.max_rows} rows. Use table names without a database prefix."
        ),
    )
    def run_sql(sql: str) -> QueryResult:
        with readable_errors():
            return gateway.run(sql)

    return server


def main() -> None:
    # Over stdio, stdout carries the protocol, so logs must go to stderr.
    logging.basicConfig(stream=sys.stderr, level=logging.INFO)
    try:
        gateway = Gateway.from_settings(Settings.from_env())
    except ConfigError as error:
        sys.exit(f"Gateway did not start: {error}")
    create_server(gateway).run("stdio")


if __name__ == "__main__":
    main()
