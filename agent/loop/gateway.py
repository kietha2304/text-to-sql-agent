"""Connect to the gateway, the only way the agent reaches data."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from anthropic.lib.tools import BetaAsyncFunctionTool
from anthropic.lib.tools.mcp import async_mcp_tool
from mcp import Client, StdioServerParameters
from mcp.shared.exceptions import ConnectionClosedError

from agent.errors import AgentError
from agent.loop.knowledge import ROOT

ENV_FILE = ROOT / "gateway/.env"


@asynccontextmanager
async def gateway_tools(env_file: Path = ENV_FILE) -> AsyncIterator[list[BetaAsyncFunctionTool]]:
    """Start the gateway and yield its MCP tools, ready for Claude to call.

    The agent passes on the path of the gateway's settings and never reads them. The
    gateway does not get the agent's environment, so it never sees the Claude API key.
    """
    if not env_file.exists():
        raise AgentError(f"{env_file} not found. See Run it in gateway/README.md.")
    server = StdioServerParameters(
        command="uv",
        args=[
            "run", "--project", "gateway", "--env-file", str(env_file.resolve()),
            "python", "-m", "gateway.server",
        ],
        cwd=ROOT,
    )  # fmt: skip
    try:
        async with Client(server) as client:
            yield [async_mcp_tool(tool, client) for tool in (await client.list_tools()).tools]
    except BaseExceptionGroup as group:
        # The MCP client wraps every error in groups, including ones raised by our own code.
        error: BaseException = group
        while isinstance(error, BaseExceptionGroup) and len(error.exceptions) == 1:
            error = error.exceptions[0]
        if isinstance(error, ConnectionClosedError):
            raise AgentError("The gateway stopped. If it gave a reason, it is above.") from None
        raise error from None
