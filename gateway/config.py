import os
import re
from dataclasses import dataclass
from pathlib import Path

from gateway.errors import ConfigError

ROOT = Path(__file__).resolve().parent.parent


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"Set {name}. See Settings in gateway/README.md.")
    return value


def positive_int(name: str, default: int) -> int:
    raw = os.environ.get(name) or str(default)
    if not raw.isdigit() or int(raw) < 1:
        raise ConfigError(f"{name} must be a whole number above 0, got {raw!r}.")
    return int(raw)


@dataclass(frozen=True)
class Account:
    """The one account whose rows may be read."""

    column: str
    id: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", self.id):
            raise ConfigError(
                "The account ID may contain only letters, digits, '_', '.' and '-'."
            )


def account_from_env() -> Account | None:
    """Return the account to filter by, or None when the users may see every row.

    There is no default, so filtering is only ever off because someone chose that.
    """
    audience = required("GATEWAY_AUDIENCE")
    if audience == "account":
        return Account(required("GATEWAY_ACCOUNT_COLUMN"), required("GATEWAY_ACCOUNT_ID"))
    if audience != "internal":
        raise ConfigError(f"GATEWAY_AUDIENCE must be internal or account, got {audience!r}.")
    if os.environ.get("GATEWAY_ACCOUNT_ID"):
        raise ConfigError(
            "GATEWAY_ACCOUNT_ID is set, but GATEWAY_AUDIENCE=internal does not filter by "
            "account. Use GATEWAY_AUDIENCE=account, or clear GATEWAY_ACCOUNT_ID."
        )
    return None


@dataclass(frozen=True)
class Settings:
    engine: str
    account: Account | None
    tables: list[str]  # Patterns such as gold.*; empty means use the dbt exposure
    manifest: Path
    max_rows: int
    timeout_seconds: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            engine=os.environ.get("GATEWAY_ENGINE") or "clickhouse",
            account=account_from_env(),
            tables=[t.strip() for t in os.environ.get("GATEWAY_TABLES", "").split(",") if t.strip()],
            manifest=Path(
                os.environ.get("GATEWAY_MANIFEST") or ROOT / "data/target/manifest.json"
            ),
            max_rows=positive_int("GATEWAY_MAX_ROWS", 1000),
            timeout_seconds=positive_int("GATEWAY_TIMEOUT_SECONDS", 30),
        )
