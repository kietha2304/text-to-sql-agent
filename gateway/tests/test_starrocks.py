"""The database user must be read-only, and the gateway must notice when it is not."""

import pytest

from gateway.errors import ConfigError, GatewayError
from gateway.guard.sql_guard import parse_select
from gateway.tests.conftest import DATABASE, make_engine

USER = "gateway_test_other"
ROLE = "gateway_test_role"
T = f"{DATABASE}.fct_subscriptions"
NEW = f"{DATABASE}.x"


@pytest.fixture
def other_user(root):
    """A user and two roles without privileges, for a test to add some."""

    def clean():
        root.execute(f"DROP USER IF EXISTS '{USER}'@'%'")
        for role in (ROLE, f"{ROLE}_inner"):
            root.execute(f"DROP ROLE IF EXISTS {role}")

    clean()
    root.execute(f"CREATE USER '{USER}'@'%' IDENTIFIED BY 'test'")
    root.execute(f"CREATE ROLE {ROLE}")
    root.execute(f"CREATE ROLE {ROLE}_inner")
    yield root.execute
    clean()


def test_read_only_user_is_accepted(root):
    make_engine().verify_read_only()


def test_read_only_role_is_accepted(other_user):
    other_user(f"GRANT SELECT ON ALL TABLES IN DATABASE {DATABASE} TO ROLE {ROLE}")
    other_user(f"GRANT {ROLE} TO USER '{USER}'@'%'")
    other_user(f"ALTER USER '{USER}'@'%' DEFAULT ROLE {ROLE}")
    make_engine(USER).verify_read_only()


@pytest.mark.parametrize("through_role", [False, True], ids=["direct", "nested role"])
@pytest.mark.parametrize(
    "privilege",
    [
        f"INSERT ON ALL TABLES IN DATABASE {DATABASE}",
        f"SELECT, DELETE ON ALL TABLES IN DATABASE {DATABASE}",
        f"UPDATE ON TABLE {T}",
        f"DROP ON TABLE {T}",
        f"ALTER ON TABLE {T}",
        f"EXPORT ON TABLE {T}",
        f"ALL ON TABLE {T}",
        f"CREATE TABLE ON DATABASE {DATABASE}",
        f"CREATE VIEW ON DATABASE {DATABASE}",
        "CREATE DATABASE ON CATALOG default_catalog",
        "OPERATE ON SYSTEM",
        "FILE ON SYSTEM",
    ],
)
def test_users_who_can_write_are_refused(other_user, privilege, through_role):
    if through_role:
        other_user(f"GRANT {privilege} TO ROLE {ROLE}_inner")
        other_user(f"GRANT {ROLE}_inner TO ROLE {ROLE}")
        other_user(f"GRANT {ROLE} TO USER '{USER}'@'%'")
        other_user(f"ALTER USER '{USER}'@'%' DEFAULT ROLE {ROLE}")
    else:
        other_user(f"GRANT {privilege} TO USER '{USER}'@'%'")
    with pytest.raises(ConfigError):
        make_engine(USER).verify_read_only()


def test_user_who_can_pass_on_access_is_refused(other_user):
    other_user(
        f"GRANT SELECT ON ALL TABLES IN DATABASE {DATABASE} TO USER '{USER}'@'%' WITH GRANT OPTION"
    )
    with pytest.raises(ConfigError, match="not read-only"):
        make_engine(USER).verify_read_only()


def test_root_is_refused(root):
    with pytest.raises(ConfigError, match="not read-only"):
        make_engine("root", "").verify_read_only()


@pytest.mark.parametrize(
    "sql",
    [
        f"INSERT INTO {T} (subscription_id) VALUES ('x')",
        f"INSERT OVERWRITE {T} SELECT * FROM {T}",
        f"DELETE FROM {T} WHERE subscription_id = 's1'",
        f"TRUNCATE TABLE {T}",
        f"DROP TABLE {T}",
        f"ALTER TABLE {T} ADD COLUMN x INT",
        f"CREATE TABLE {NEW} (a INT)",
        f"CREATE VIEW {NEW} AS SELECT 1 AS a",
        f"SUBMIT TASK {DATABASE}.t AS CREATE TABLE {NEW} AS SELECT 1 AS a",
        "SET GLOBAL query_timeout = 5",
        "ADMIN SET FRONTEND CONFIG ('query_detail_explain_level' = 'x')",
        "CREATE USER gateway_test_new",
        "CREATE DATABASE gateway_test_new",
        f"DROP DATABASE {DATABASE}",
    ],
)
def test_database_refuses_writes_even_without_the_guard(root, sql):
    with pytest.raises(GatewayError, match="Access denied"):
        make_engine().execute(sql)


@pytest.mark.parametrize(
    "sql",
    [
        f"CREATE TEMPORARY TABLE {NEW} (a INT) PROPERTIES ('replication_num' = '1')",
        "SELECT 1 INTO OUTFILE 'file:///tmp/gateway_test_' FORMAT AS CSV",
        "INSERT INTO FILES ('path' = 'file:///tmp/gateway_test_', 'format' = 'csv') SELECT 1 AS a",
        "SELECT * FROM FILES ('path' = 'file:///etc/hostname', 'format' = 'csv', "
        "'csv.column_separator' = ',')",
    ],
    ids=["temporary table", "write a file", "write a file with FILES", "read a server file"],
)
def test_guard_stops_what_the_database_allows_a_read_only_user(root, sql):
    """These work for a SELECT-only user, so nothing but the guard stops them."""
    make_engine().execute(sql)
    with pytest.raises(GatewayError):
        parse_select(sql, "starrocks")


def test_slow_queries_are_stopped(root):
    with pytest.raises(GatewayError, match="(?i)timeout"):
        make_engine(timeout_seconds=1).execute("SELECT sleep(20)")
