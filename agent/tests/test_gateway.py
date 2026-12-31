"""The agent with the real gateway. The model is scripted.

The last test needs a throwaway ClickHouse, whose port is in CLICKHOUSE_TEST_PORT.
"""

import json
import os
import subprocess

import pytest

from agent.errors import AgentError
from agent.loop.gateway import gateway_tools
from agent.loop.knowledge import ROOT
from agent.loop.run import answer
from agent.tests.scripted_model import Script, call, calls, checks, picks, reply, says

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_a_gateway_that_does_not_start_gives_one_readable_error(tmp_path):
    settings = tmp_path / "gateway.env"
    with pytest.raises(AgentError, match="not found"):
        async with gateway_tools(settings):
            pass
    settings.write_text("GATEWAY_ENGINE=clickhouse\n")  # nothing else
    with pytest.raises(AgentError, match="The gateway stopped"):
        async with gateway_tools(settings):
            pass


async def test_answers_with_a_chart_from_the_real_gateway(tmp_path):
    if "CLICKHOUSE_TEST_PORT" not in os.environ:
        pytest.skip("CLICKHOUSE_TEST_PORT is not set")
    folder = tmp_path / "a folder with spaces"  # like the one this project is in
    command = ["uv", "run", "--project", "gateway", "python", "-m", "agent.tests.sample_data"]
    subprocess.run([*command, str(folder)], cwd=ROOT, check=True)

    month = "subscription__started_on__month"
    bars = {
        "mark": "bar",
        "encoding": {
            "x": {"field": month, "type": "temporal", "timeUnit": "yearmonth"},
            "y": {"field": "mrr", "type": "quantitative"},
        },
    }
    script = Script(
        [
            picks(),
            reply(
                call(
                    "query_metrics", {"metrics": ["mrr"], "group_by": [month], "order_by": [month]}
                ),
                call("run_sql", {"sql": "SELECT nope FROM fct_subscriptions"}),
            ),
            calls("show_chart", result="r1", title="MRR by month", spec=bars),
            says("MRR by first month:\n\n[[d3]]"),
            checks("answer"),
        ]
    )
    steps = {}
    found = await answer(
        "MRR by month?",
        on_step=lambda step: steps.update({step["id"]: step}),
        env_file=folder / "gateway.env",
        models=script.models(),
    )

    offered = {tool["name"] for tool in script.requests[1]["tools"]}
    assert offered == {"open_knowledge", "query_metrics", "run_sql", "show_chart", "show_table"}
    chart = found.blocks[1]
    assert chart["columns"] == [month, "mrr"]
    assert chart["rows"] == [["2026-01-01", 30.5], ["2026-02-01", 30.0]]  # only this account's
    failed = [step for step in steps.values() if step["status"] == "error"]
    assert len(failed) == 1 and "nope" in failed[0]["error"]
    json.dumps([*steps.values(), *found.blocks])  # both are saved as JSON
