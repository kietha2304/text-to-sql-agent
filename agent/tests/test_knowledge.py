import pytest
from anthropic.lib.tools import ToolError

from agent.loop.knowledge import KNOWLEDGE, list_domains, load_domains, open_knowledge


@pytest.fixture
def anyio_backend():
    return "asyncio"


def test_one_domain_does_not_load_another(tmp_path):
    for name in ["AGENT.md", "glossary.md", "conventions.md"]:
        (tmp_path / name).write_text(name)
    for domain in ["billing", "support"]:
        (tmp_path / "domains" / domain / "tables").mkdir(parents=True)
        (tmp_path / "domains" / domain / "INDEX.md").write_text(f"{domain} index")
        (tmp_path / "domains" / domain / "tables/t.md").write_text(f"{domain} notes")

    assert list_domains(tmp_path) == ["billing", "support"]
    text = load_domains(["billing"], tmp_path)
    assert "glossary.md" in text and "conventions.md" in text and "billing index" in text
    assert "support" not in text and "notes" not in text


def test_every_domain_is_in_the_index_the_router_reads():
    guide = (KNOWLEDGE / "AGENT.md").read_text()
    for domain in list_domains():
        assert f"domains/{domain}/INDEX.md" in guide


@pytest.mark.anyio
async def test_opens_only_knowledge_files():
    assert "# Metrics" in await open_knowledge.call({"path": "generated/metrics.md"})
    with pytest.raises(ToolError, match="Did you mean generated/metrics.md"):
        await open_knowledge.call({"path": "../../generated/metrics.md"})
    for path in ["../gateway/.env", "/etc/hosts", "."]:
        with pytest.raises(ToolError, match="No knowledge file"):
            await open_knowledge.call({"path": path})
