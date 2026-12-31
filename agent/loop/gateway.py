"""Connect to the gateway, the only way the agent reaches data."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool, ToolException
from mcp import Client, StdioServerParameters
from mcp.shared.exceptions import ConnectionClosedError
from mcp.types import Tool

from agent.errors import AgentError
from agent.loop.knowledge import ROOT

ENV_FILE = ROOT / "gateway/.env"
# knowledge/ lists every metric and table, with more about each. These are for agents without it, and
# the model would read their descriptions with every request.
LEFT_OUT = {"list_metrics", "describe_table"}


@asynccontextmanager
async def gateway_tools(env_file: Path = ENV_FILE) -> AsyncIterator[list[BaseTool]]:
    """Start the gateway and yield its MCP tools as LangChain tools.

    The agent passes on the path of the gateway's settings and never reads them. From its own
    environment the gateway gets only settings meant for it, which win over the file, and never the
    model's API key.
    """
    if not env_file.exists():
        raise AgentError(f"{env_file} not found. See Run it in gateway/README.md.")
    # uv reads this option as a list separated by spaces, so spaces in the path need a backslash.
    env_path = str(env_file.resolve()).replace(" ", "\\ ")
    server = StdioServerParameters(
        command="uv",
        args=[
            "run", "--project", "gateway", "--env-file", env_path,
            "python", "-m", "gateway.server",
        ],
        cwd=ROOT,
        env={k: v for k, v in os.environ.items() if k.startswith(("GATEWAY_", "CLICKHOUSE_"))},
    )  # fmt: skip
    try:
        async with Client(server) as client:
            tools = (await client.list_tools()).tools
            yield [as_langchain_tool(tool, client) for tool in tools if tool.name not in LEFT_OUT]
    except BaseExceptionGroup as group:
        # The MCP client wraps every error in groups, including ones raised by our own code.
        error: BaseException = group
        while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        if isinstance(error, ConnectionClosedError):
            raise AgentError("The gateway stopped. If it gave a reason, it is above.") from None
        raise error from None


def as_langchain_tool(tool: Tool, client: Client) -> BaseTool:
    """The model reads the text of a result. The same result as data is kept for charts and tables."""

    async def call(**arguments: Any) -> tuple[str, Any]:
        result = await client.call_tool(tool.name, arguments)
        text = "\n".join(block.text for block in result.content if block.type == "text")
        if result.is_error:
            raise ToolException(text)
        return text, result.structured_content

    return StructuredTool(
        name=tool.name,
        description=tool.description or "",
        args_schema=tool.input_schema,
        coroutine=call,
        response_format="content_and_artifact",
    )
