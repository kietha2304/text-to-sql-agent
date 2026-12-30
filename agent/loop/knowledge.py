"""Load knowledge/ the way it is laid out: from the index, to a domain, to single files."""

import difflib
import hashlib
import re
from collections.abc import Iterable
from pathlib import Path

from langchain_core.tools import BaseTool, ToolException, tool

ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE = ROOT / "knowledge"
GUIDE = "AGENT.md"  # the workflow and the index of domains
SHARED = [GUIDE, "GLOSSARY.md", "CONVENTIONS.md"]  # these apply to every domain


def list_domains(folder: Path = KNOWLEDGE) -> list[str]:
    return sorted(path.parent.name for path in folder.glob("domains/*/INDEX.md"))


def describe_domains(folder: Path = KNOWLEDGE) -> dict[str, str]:
    """What each domain is for, from the index in AGENT.md."""
    row = re.compile(r"^\| \[([\w-]+)\]\([^)]*\) \| (.+) \|$", re.MULTILINE)
    uses = dict(row.findall((folder / GUIDE).read_text()))
    return {name: uses[name] for name in list_domains(folder) if name in uses}


def load_files(names: Iterable[str], folder: Path = KNOWLEDGE) -> str:
    return "\n\n".join(
        f'<file path="{name}">\n{(folder / name).read_text().strip()}\n</file>' for name in names
    )


def load_domains(domains: Iterable[str], folder: Path = KNOWLEDGE) -> list[str]:
    """Return the shared files, then the index of each domain. The model opens the rest itself.

    They are apart, and the domains always in one order, so that other questions start the same.
    """
    indexes = [f"domains/{name}/INDEX.md" for name in sorted(set(domains))]
    return [load_files(SHARED, folder), *(load_files([index], folder) for index in indexes)]


def fingerprint(folder: Path = KNOWLEDGE) -> str:
    """Changes with every edit. A number found under an older definition should not be used again."""
    found = hashlib.sha256()
    for name in list_files(folder):
        found.update(name.encode() + (folder / name).read_bytes())
    return found.hexdigest()[:12]


def list_files(folder: Path) -> list[str]:
    return sorted(
        file.relative_to(folder).as_posix()
        for file in folder.rglob("*")
        if file.suffix in {".md", ".sql"}
    )


def knowledge_tool(folder: Path = KNOWLEDGE) -> BaseTool:
    @tool
    def open_knowledge(path: str) -> str:
        """Open one knowledge file that AGENT.md or an INDEX.md points to.

        Args:
            path: Path from the knowledge folder, such as domains/commercial/tables/fct_orders.md.
        """
        # Only listed files can be opened, so a path cannot lead outside the folder.
        names = list_files(folder)
        if path not in names:
            any_case = {name.lower(): name for name in names}
            close = difflib.get_close_matches(path.lower(), any_case, n=3, cutoff=0.4)
            hint = f" Did you mean {', '.join(any_case[name] for name in close)}?" if close else ""
            raise ToolException(f"No knowledge file {path!r}.{hint}")
        return load_files([path], folder)

    return open_knowledge
