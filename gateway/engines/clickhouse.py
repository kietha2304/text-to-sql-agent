import logging
import os
import re
import threading
from typing import Any

import clickhouse_connect
from clickhouse_connect.driver.exceptions import ClickHouseError, ProgrammingError
from sqlglot import exp

from gateway.config import positive_int, required
from gateway.errors import ConfigError, GatewayError

log = logging.getLogger(__name__)

READ_GRANT = re.compile(r"GRANT SELECT(\([^)]*\))? ON \S+ TO \S+|REVOKE .+")
# ClickHouse differs from standard SQL unless these are on: a row without a match in an outer join
# gets 0 or '' instead of NULL, a column can mean an alias of the same name, and CAST refuses NULL.
STANDARD_SQL = {"join_use_nulls": 1, "prefer_column_name_to_alias": 1, "cast_keep_nullable": 1}


class ClickHouseEngine:
    """Talks to ClickHouse over HTTP. A dbt schema is a ClickHouse database."""

    dialect = "clickhouse"

    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
        timeout_seconds: int,
        ssl_ca: str | None = None,
    ):
        self._options: dict[str, Any] = {
            "host": host,
            "port": port,
            "username": user,
            "password": password,
            "secure": bool(ssl_ca),
            "ca_cert": ssl_ca,
            "connect_timeout": 10,
            # The server stops the query first; this covers a server that hangs.
            "send_receive_timeout": timeout_seconds + 5,
            # Queries at the same time cannot share a session, and nothing here needs one.
            "autogenerate_session_id": False,
            "settings": STANDARD_SQL | {"max_execution_time": timeout_seconds},
        }
        self._client = None
        self._lock = threading.Lock()

    @classmethod
    def from_env(cls, timeout_seconds: int) -> "ClickHouseEngine":
        return cls(
            host=required("CLICKHOUSE_HOST"),
            port=positive_int("CLICKHOUSE_PORT", 8123),
            user=required("CLICKHOUSE_USER"),
            password=os.environ.get("CLICKHOUSE_PASSWORD", ""),
            timeout_seconds=timeout_seconds,
            ssl_ca=os.environ.get("CLICKHOUSE_SSL_CA") or None,
        )

    def _connect(self):
        with self._lock:
            if self._client is None:
                self._client = clickhouse_connect.get_client(**self._options)
            return self._client

    def execute(self, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
        try:
            result = self._connect().query(sql)
        except ProgrammingError as error:  # raised here, before anything is sent
            raise ConfigError(
                f"The ClickHouse user has the wrong settings: {error}. "
                "See infra/policies/clickhouse_readonly.sql."
            ) from error
        except ClickHouseError as error:
            if error.code is None:  # not an answer from ClickHouse
                log.error("No answer from ClickHouse: %s", error)
                raise GatewayError("The data platform is unavailable. Try again later.") from error
            log.warning("ClickHouse rejected a query: %s", error)
            raise GatewayError(f"ClickHouse could not run the query: {_reason(error)}") from error
        return list(result.column_names), list(result.result_rows)

    def adapt(self, query: exp.Query) -> None:
        for division in list(query.find_all(exp.Div)):
            _divide_exactly(division)
        for shift in list(query.find_all(exp.DateAdd, exp.DateSub)):
            _shift_date(shift)
        for union in query.find_all(exp.SetOperation):
            _sort_all_parts(union)
        for select in query.find_all(exp.Select):
            _name_results(select)
            _sort_by_results(select)

    def verify_read_only(self) -> None:
        try:
            # FINAL lists what the user's roles may do as if it were granted to the user.
            grants = [str(row[0]) for row in self.execute("SHOW GRANTS FINAL")[1]]
            readonly = self.execute("SELECT getSetting('readonly')")[1][0][0]
        except GatewayError as error:
            raise ConfigError(f"Cannot check the ClickHouse user's privileges. {error}") from error
        problem = next((grant for grant in grants if not READ_GRANT.fullmatch(grant)), None)
        if problem or int(readonly) != 1:
            raise ConfigError(
                f"The ClickHouse user is not read-only: {problem or f'readonly is {readonly}'}. "
                "Use a user with SELECT only and readonly = 1. "
                "See infra/policies/clickhouse_readonly.sql."
            )


def _divide_exactly(division: exp.Div) -> None:
    """Between decimals, 1.00 / 3 would be 0.33 and a share of 0.004 would be 0.00. A division by
    zero would be an error, where it should have no result."""
    amount, divisor = division.this, division.expression
    division.set("this", exp.Anonymous(this="toFloat64", expressions=[amount]))
    division.set("expression", exp.Nullif(this=divisor, expression=exp.Literal.number(0)))


def _shift_date(shift: exp.DateAdd | exp.DateSub) -> None:
    """date_sub(n.today, INTERVAL 30 DAY) would be an error: ClickHouse takes n for a unit, minutes."""
    if isinstance(shift.expression, exp.Interval):
        kind = exp.Sub if isinstance(shift, exp.DateSub) else exp.Add
        shift.replace(exp.paren(kind(this=shift.this, expression=shift.expression), copy=False))


def _name_results(select: exp.Select) -> None:
    """In a join, SELECT o.market_code would sometimes be called o.market_code instead of market_code."""
    names = [
        exp.alias_(result, result.this.copy())
        if isinstance(result, exp.Column) and result.table and not result.is_star
        else result
        for result in select.expressions
    ]
    select.set("expressions", names)


def _sort_all_parts(union: exp.SetOperation) -> None:
    """ORDER BY and LIMIT after a UNION would apply to its last part only."""
    if isinstance(union.parent, exp.SetOperation) or not isinstance(union.expression, exp.Select):
        return
    for part in ("order", "limit", "offset"):
        if value := union.expression.args.get(part):
            union.expression.set(part, None)
            union.set(part, value)


def _sort_by_results(select: exp.Select) -> None:
    """ORDER BY total would sort by a column total, if there is one, and not by the result called that.
    A number stands for the result in that place."""
    order = select.args.get("order")
    if not order or any(result.is_star for result in select.expressions):
        return
    places = {result.alias_or_name: n for n, result in enumerate(select.expressions, 1)}
    for item in order.expressions:
        column = item.this
        if isinstance(column, exp.Column) and not column.table and column.name in places:
            item.set("this", exp.Literal.number(places[column.name]))


def _reason(error: ClickHouseError) -> str:
    """ClickHouse's explanation, without the query it repeats, which has the account's filter in it."""
    text = str(error).split("DB::Exception: ")[-1]
    text = re.sub(r"\s*\(version .*", "", text, flags=re.S)
    return re.sub(r",?\s*[Ii]n (scope|query:?) .*(?=\. \([A-Z_]+\)|\.? Maybe you meant|$)", "", text, flags=re.S)
