"""Load knowledge/ the way it is laid out: from the index, to a domain, to single files."""

import difflib
from collections.abc import Iterable
from pathlib import Path

from anthropic import beta_async_tool
from anthropic.lib.tools import ToolError

ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE = ROOT / "knowledge"
GUIDE = "AGENT.md"  # the workflow and the index of domains
SHARED = [GUIDE, "glossary.md", "conventions.md"]  # these apply to every domain


def list_domains(folder: Path = KNOWLEDGE) -> list[str]:
    return sorted(path.parent.name for path in folder.glob("domains/*/INDEX.md"))


def load_files(names: Iterable[str], folder: Path = KNOWLEDGE) -> str:
    return "\n\n".join(
        f'<file path="{name}">\n{(folder / name).read_text().strip()}\n</file>' for name in names
    )


def load_domains(domains: Iterable[str], folder: Path = KNOWLEDGE) -> str:
    """Return the shared files and each domain's index. Claude opens the rest when it needs it."""
    return load_files([*SHARED, *(f"domains/{name}/INDEX.md" for name in domains)], folder)


@beta_async_tool
async def open_knowledge(path: str) -> str:
    """Open one knowledge file that AGENT.md or an INDEX.md points to.

    Args:
        path: Path from the knowledge folder, such as generated/metrics.md.
    """
    # Only listed files can be opened, so a path cannot lead outside the folder.
    names = [
        file.relative_to(KNOWLEDGE).as_posix()
        for file in KNOWLEDGE.rglob("*")
        if file.suffix in {".md", ".sql"}
    ]
    if path not in names:
        close = difflib.get_close_matches(path, names, n=3, cutoff=0.4)
        hint = f" Did you mean {', '.join(close)}?" if close else ""
        raise ToolError(f"No knowledge file {path!r}.{hint}")
    return load_files([path])
