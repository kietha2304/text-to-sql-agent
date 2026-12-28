from typing import Any, Protocol


class Engine(Protocol):
    """What a data platform must provide. Nothing outside engines/ is platform-specific."""

    dialect: str  # sqlglot dialect name, used to parse and write SQL
    catalog: str | None  # catalog that holds the dbt models, if the platform has catalogs
    schema: str | None  # schema that holds every model; None uses each model's own dbt schema

    def verify_read_only(self) -> None:
        """Raise ConfigError unless the connection is known to be read-only."""

    def execute(self, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
        """Run one query and return column names and rows."""
