import pytest

from agent.errors import AgentError
from agent.loop.gateway import gateway_tools


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_a_gateway_that_does_not_start_gives_one_readable_error(tmp_path):
    settings = tmp_path / "gateway.env"
    with pytest.raises(AgentError, match="not found"):
        async with gateway_tools(settings):
            pass
    settings.write_text("GATEWAY_ENGINE=starrocks\n")  # nothing else
    with pytest.raises(AgentError, match="The gateway stopped"):
        async with gateway_tools(settings):
            pass
