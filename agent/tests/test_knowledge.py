import pytest
from langchain_core.tools import ToolException

from agent.loop.knowledge import (
    KNOWLEDGE,
    describe_domains,
    fingerprint,
    knowledge_tool,
    list_domains,
    load_domains,
)

open_knowledge = knowledge_tool()


def test_one_domain_does_not_load_another(tmp_path):
    for name in ["AGENT.md", "GLOSSARY.md", "CONVENTIONS.md"]:
        (tmp_path / name).write_text(name)
    for domain in ["billing", "support"]:
        (tmp_path / "domains" / domain / "tables").mkdir(parents=True)
        (tmp_path / "domains" / domain / "INDEX.md").write_text(f"{domain} index")
        (tmp_path / "domains" / domain / "tables/t.md").write_text(f"{domain} notes")

    assert list_domains(tmp_path) == ["billing", "support"]
    shared, billing = load_domains(["billing"], tmp_path)
    assert "GLOSSARY.md" in shared and "CONVENTIONS.md" in shared and "billing index" in billing
    assert "support" not in shared + billing and "notes" not in shared + billing

    both = load_domains(["support", "billing", "support"], tmp_path)
    assert both[:2] == [shared, billing] and len(both) == 3  # one order, whatever was picked first


def test_every_domain_is_in_the_index_the_router_reads():
    guide = (KNOWLEDGE / "AGENT.md").read_text()
    for domain in list_domains():
        assert f"domains/{domain}/INDEX.md" in guide
    uses = describe_domains()
    assert sorted(uses) == list_domains() and uses["commercial"].startswith("GMV, orders")


def test_opens_only_knowledge_files():
    path = "domains/commercial/INDEX.md"
    assert "# Commercial\n" in open_knowledge.invoke({"path": path})
    for wrong in [f"../../{path}", path.lower()]:
        with pytest.raises(ToolException, match=f"Did you mean {path}"):
            open_knowledge.invoke({"path": wrong})
    for path in ["../gateway/.env", "/etc/hosts", "."]:
        with pytest.raises(ToolException, match="No knowledge file"):
            open_knowledge.invoke({"path": path})


def test_the_fingerprint_changes_with_any_edit(tmp_path):
    (tmp_path / "metric.sql").write_text("SELECT 1")
    before = fingerprint(tmp_path)
    assert fingerprint(tmp_path) == before
    (tmp_path / "metric.sql").write_text("SELECT 2")
    assert fingerprint(tmp_path) != before
