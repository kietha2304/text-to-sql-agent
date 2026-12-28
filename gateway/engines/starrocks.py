import logging
import os
import re
from typing import Any

import pymysql

from gateway.config import positive_int, required
from gateway.errors import ConfigError, GatewayError

log = logging.getLogger(__name__)

READ_PRIVILEGES = {"SELECT", "USAGE"}


class StarRocksEngine:
    """StarRocks speaks the MySQL protocol, so a MySQL driver connects to it."""

    dialect = "starrocks"

    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str | None,
        timeout_seconds: int,
        ssl_ca: str | None = None,
        catalog: str | None = None,
    ):
        self.catalog = catalog
        self.schema = database
        self._timeout = timeout_seconds
        self._options: dict[str, Any] = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "connect_timeout": 10,
            # The server stops the query first; this covers a server that hangs.
            "read_timeout": timeout_seconds + 5,
            "autocommit": True,
        }
        if ssl_ca:
            self._options |= {
                "ssl_ca": ssl_ca,
                "ssl_verify_cert": True,
                "ssl_verify_identity": True,
            }

    @classmethod
    def from_env(cls, timeout_seconds: int) -> "StarRocksEngine":
        # Either an external catalog, where dbt says which database each model is in,
        # or one database that holds them all.
        catalog = os.environ.get("STARROCKS_CATALOG") or None
        database = os.environ.get("STARROCKS_DATABASE") or None
        if bool(catalog) == bool(database):
            raise ConfigError("Set either STARROCKS_CATALOG or STARROCKS_DATABASE, not both.")
        return cls(
            host=required("STARROCKS_HOST"),
            port=positive_int("STARROCKS_PORT", 9030),
            user=required("STARROCKS_USER"),
            password=os.environ.get("STARROCKS_PASSWORD", ""),
            database=database,
            catalog=catalog,
            timeout_seconds=timeout_seconds,
            ssl_ca=os.environ.get("STARROCKS_SSL_CA") or None,
        )

    def execute(self, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
        try:
            connection = pymysql.connect(**self._options)
        except pymysql.MySQLError as error:
            log.error("Cannot connect to StarRocks: %s", error)
            raise GatewayError("The data platform is unavailable. Try again later.") from error
        try:
            with connection.cursor() as cursor:
                # Planning gets 3 seconds by default, too short for the first query on an
                # external catalog, when StarRocks has to fetch the table's metadata.
                # The last setting avoids an "Invalid plan" error in StarRocks 4.1, for a value
                # calculated from two sums when the query has both ORDER BY and LIMIT.
                cursor.execute(
                    f"SET query_timeout = {int(self._timeout)}, "
                    "new_planner_optimize_timeout = 10000, enable_defer_project_after_topn = false"
                )
                cursor.execute(sql)
                columns = [column[0] for column in cursor.description or ()]
                return columns, list(cursor.fetchall())
        except pymysql.MySQLError as error:
            log.warning("StarRocks rejected a query: %s", error)
            raise GatewayError(f"StarRocks could not run the query: {error.args[-1]}") from error
        finally:
            connection.close()

    def verify_read_only(self) -> None:
        try:
            grants = self._grants("SHOW GRANTS", seen=set())
        except GatewayError as error:
            raise ConfigError(f"Cannot check the StarRocks user's privileges. {error}") from error
        for grant in grants:
            match = re.match(r"GRANT (.+?) ON ", grant)
            privileges = {p.strip() for p in match[1].split(",")} if match else set()
            if not privileges or not privileges <= READ_PRIVILEGES or "GRANT OPTION" in grant:
                raise ConfigError(
                    f"The StarRocks user is not read-only: {grant}. "
                    "Use a user with SELECT only. See infra/policies/starrocks_readonly.sql."
                )

    def _grants(self, sql: str, seen: set[str]) -> list[str]:
        """List privilege grants, replacing each role with the grants inside it."""
        result = []
        for row in self.execute(sql)[1]:
            grant = str(row[-1])
            if " ON " in grant:
                result.append(grant)
                continue
            roles = re.findall(r"'([^']+)'", grant.split(" TO ")[0])
            if not roles:
                result.append(grant)  # Not understood, so verify_read_only refuses it.
            for role in roles:
                if role in {"root", "db_admin", "cluster_admin", "user_admin", "security_admin"}:
                    result.append(grant)
                elif role not in seen and re.fullmatch(r"\w+", role):
                    seen.add(role)
                    result += self._grants(f"SHOW GRANTS FOR ROLE {role}", seen)
                elif role not in seen:
                    result.append(grant)
        return result
