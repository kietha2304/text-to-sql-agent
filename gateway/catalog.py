"""What the agent may use, read from the files dbt writes."""

import fnmatch
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gateway.config import Account
from gateway.errors import ConfigError
from gateway.metric_layer import Metric, MetricLayer

EXPOSURE = "analytics_agent"


@dataclass(frozen=True)
class Table:
    name: str
    schema: str
    physical_name: str
    description: str
    columns: list[dict[str, str]]
    has_account_data: bool  # False for tables marked `shared` in dbt


@dataclass(frozen=True)
class Catalog:
    tables: dict[str, Table]
    metric_layer: MetricLayer

    @property
    def metrics(self) -> dict[str, Metric]:
        return self.metric_layer.metrics

    @classmethod
    def load(cls, path: Path, account: Account | None, patterns: list[str]) -> "Catalog":
        """dbt writes both files, next to each other: the tables, and the metrics for MetricFlow."""
        files = [path, path.with_name("semantic_manifest.json")]
        for file in files:
            if not file.exists():
                raise ConfigError(f"dbt manifest not found at {file}. Run scripts/sync_knowledge.sh.")
        return cls.from_manifest(*(json.loads(f.read_text()) for f in files), account, patterns)

    @classmethod
    def from_manifest(
        cls,
        manifest: dict[str, Any],
        semantic_manifest: dict[str, Any],
        account: Account | None,
        patterns: list[str],
    ) -> "Catalog":
        node_ids = _matching(manifest, patterns) if patterns else _exposed(manifest)
        tables = [_table(manifest["nodes"][node_id], account) for node_id in node_ids]
        names = {(t.schema, t.physical_name): t.name for t in tables}
        return cls({t.name: t for t in tables}, MetricLayer.load(semantic_manifest, names))


def _clean(text: str | None) -> str:
    return " ".join((text or "").split())


def _exposed(manifest: dict[str, Any]) -> list[str]:
    exposure = next((e for e in manifest["exposures"].values() if e["name"] == EXPOSURE), None)
    if exposure is None:
        raise ConfigError(
            f"Exposure {EXPOSURE!r} not found in the dbt manifest. Add it, or set GATEWAY_TABLES."
        )
    return [n for n in exposure["depends_on"]["nodes"] if n.startswith("model.")]


def _matching(manifest: dict[str, Any], patterns: list[str]) -> list[str]:
    """Models whose schema.name matches a pattern, minus those matching a !pattern.

    A pattern matching nothing is refused, because it is probably a typing mistake.
    """
    names = {
        node_id: f"{node['schema']}.{node['name']}"
        for node_id, node in manifest["nodes"].items()
        if node_id.startswith("model.") and node["config"].get("materialized") != "ephemeral"
    }
    included, excluded = set(), set()
    for pattern in patterns:
        wanted = pattern.removeprefix("!")
        matches = {i for i, name in names.items() if fnmatch.fnmatchcase(name, wanted)}
        if not matches:
            raise ConfigError(f"GATEWAY_TABLES: {pattern!r} matches no dbt model.")
        (excluded if pattern.startswith("!") else included).update(matches)
    return [node_id for node_id in names if node_id in included - excluded]


def _table(node: dict[str, Any], account: Account | None) -> Table:
    shared = node["config"].get("meta", {}).get("shared") is True
    if account and not shared and account.column not in node["columns"]:
        raise ConfigError(
            f"Model {node['name']} has no documented {account.column} column, so it cannot be "
            "limited to one account. Add it, or set `meta: {shared: true}` if the table "
            "holds no account data."
        )
    return Table(
        name=node["name"],
        schema=node["schema"],
        physical_name=node.get("alias") or node["name"],
        description=_clean(node["description"]),
        columns=[
            {
                "name": column["name"],
                "type": column.get("data_type") or "",
                "description": _clean(column["description"]),
            }
            for column in node["columns"].values()
        ],
        has_account_data=not shared,
    )
