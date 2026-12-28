"""Call the tools the way an MCP client does."""

import asyncio
import dataclasses

import pytest
from mcp import Client

from gateway.errors import GatewayError
from gateway.server import create_server


def call(gateway, tool, arguments):
    async def run():
        async with Client(create_server(gateway)) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


def test_tools_are_listed_and_never_take_an_account(gateway):
    async def run():
        async with Client(create_server(gateway)) as client:
            return (await client.list_tools()).tools

    tools = asyncio.run(run())
    assert {t.name for t in tools} == {"list_metrics", "query_metrics", "describe_table", "run_sql"}
    for tool in tools:
        assert not any("account" in name for name in tool.input_schema["properties"])


def test_each_tool_works(gateway):
    assert not call(gateway, "list_metrics", {}).is_error
    result = call(gateway, "query_metrics", {"metrics": ["mrr"]})
    assert result.structured_content["rows"] == [["60.50"]]
    result = call(gateway, "describe_table", {"table": "fct_subscriptions"})
    assert result.structured_content["columns"][0]["name"] == "subscription_id"
    result = call(gateway, "run_sql", {"sql": "SELECT count(*) AS n FROM fct_subscriptions"})
    assert result.structured_content["rows"] == [[4]]


def test_writes_return_a_readable_error_and_change_nothing(gateway):
    for sql in ["DELETE FROM fct_subscriptions", "DROP TABLE fct_subscriptions"]:
        result = call(gateway, "run_sql", {"sql": sql})
        assert result.is_error
        assert "Only SELECT statements are allowed" in result.content[0].text
    assert gateway.run("SELECT count(*) FROM fct_subscriptions").rows == [[4]]


def test_row_limit(gateway):
    gateway = dataclasses.replace(gateway, max_rows=2)
    sql = "SELECT subscription_id FROM fct_subscriptions ORDER BY 1 DESC"
    result = gateway.run(sql)
    assert result.rows == [["s4"], ["s3"]]
    assert result.truncated
    assert gateway.run(f"{sql} LIMIT 1000").truncated
    assert not gateway.run(f"{sql} LIMIT 1").truncated
    assert gateway.run(f"{sql} LIMIT 1 OFFSET 1").rows == [["s3"]]
    with pytest.raises(GatewayError):
        gateway.run(f"{sql} LIMIT 1 + 1")
