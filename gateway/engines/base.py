from typing import Any, Protocol

from sqlglot import exp


class Engine(Protocol):
    """What a data platform must provide. Nothing outside engines/ connects to one."""

    dialect: str  # sqlglot dialect name, used to parse and write SQL

    def verify_read_only(self) -> None:
        """Raise ConfigError unless the connection is known to be read-only."""

    def adapt(self, query: exp.Query) -> None:
        """Change what the platform would otherwise calculate differently from standard SQL."""

    def execute(self, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
        """Run one query and return column names and rows."""
