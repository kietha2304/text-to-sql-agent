"""The one path to the database. Every tool that reads data goes through here."""

import datetime
import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field
from sqlglot import exp

from gateway.catalog import Catalog
from gateway.config import Account, Settings
from gateway.engines import create_engine
from gateway.engines.base import Engine
from gateway.errors import GatewayError
from gateway.guard.sql_guard import check_select, parse_select
from gateway.scoping.account import scope_tables

log = logging.getLogger(__name__)


class QueryResult(BaseModel):
    columns: list[str]
    rows: list[list[Any]]
    truncated: bool = Field(description="True if more rows exist than were returned")
    sql: str = Field(description="The query, before account scoping was applied")


@dataclass(frozen=True)
class Gateway:
    engine: Engine
    catalog: Catalog
    account: Account | None  # None for internal users, who see every row
    max_rows: int

    @classmethod
    def from_settings(cls, settings: Settings) -> "Gateway":
        catalog = Catalog.load(settings.manifest, settings.account, settings.tables)
        engine = create_engine(settings)
        engine.verify_read_only()
        return cls(engine, catalog, settings.account, settings.max_rows)

    def run(self, sql: str) -> QueryResult:
        dialect = self.engine.dialect
        query = parse_select(sql, dialect)  # 1. SELECT only
        shown_sql = query.sql(dialect, comments=False)
        self.engine.adapt(query)
        scope_tables(query, self.catalog, self.account)  # 2. approved tables and rows
        limit_rows(query, self.max_rows + 1)  # 3. row limit, plus one to detect more

        # 4. Run SQL rebuilt from the checked tree, never the text we were sent.
        #    It is checked once more, in case rebuilding it went wrong.
        final_sql = query.sql(dialect, comments=False)
        check_select(final_sql, dialect)
        log.info("account=%s sql=%s", self.account.id if self.account else "all", final_sql)
        columns, rows = self.engine.execute(final_sql)
        return QueryResult(
            columns=columns,
            rows=[[to_json(value) for value in row] for row in rows[: self.max_rows]],
            truncated=len(rows) > self.max_rows,
            sql=shown_sql,
        )


def limit_rows(query: exp.Query, maximum: int) -> None:
    """Add a LIMIT, or lower the existing one."""
    limit = query.args.get("limit")
    if limit is not None:
        value = limit.expression if isinstance(limit, exp.Limit) else None
        if not isinstance(value, exp.Literal) or not value.this.isdigit():
            raise GatewayError("LIMIT must be a plain whole number.")
        extras = [key for key, part in limit.args.items() if part and key not in ("expression", "offset")]
        if extras:
            raise GatewayError("LIMIT takes only a number here. Put LIMIT BY in a subquery.")
        maximum = min(maximum, int(value.this))
        offset = limit.args.get("offset")
        if offset is not None:
            raise GatewayError("Write LIMIT 10 OFFSET 20 instead of LIMIT 20, 10.")
    query.set("limit", exp.Limit(expression=exp.Literal.number(maximum)))


def to_json(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Decimal):
        return str(value)  # A float would lose precision on money.
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    return str(value)
