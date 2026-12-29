"""Load knowledge/ the way it is laid out: from the index, to a domain, to single files."""

import difflib
import hashlib
from collections.abc import Iterable
from pathlib import Path

from langchain_core.tools import BaseTool, ToolException, tool

ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE = ROOT / "knowledge"
GUIDE = "AGENT.md"  # the workflow and the index of domains
SHARED = [GUIDE, "GLOSSARY.md", "CONVENTIONS.md"]  # these apply to every domain


def list_domains(folder: Path = KNOWLEDGE) -> list[str]:
    return sorted(path.parent.name for path in folder.glob("domains/*/INDEX.md"))


def load_files(names: Iterable[str], folder: Path = KNOWLEDGE) -> str:
    return "\n\n".join(
        f'<file path="{name}">\n{(folder / name).read_text().strip()}\n</file>' for name in names
    )


def load_domains(domains: Iterable[str], folder: Path = KNOWLEDGE) -> str:
    """Return the shared files and each domain's index. The model opens the rest when it needs it."""
    return load_files([*SHARED, *(f"domains/{name}/INDEX.md" for name in domains)], folder)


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
