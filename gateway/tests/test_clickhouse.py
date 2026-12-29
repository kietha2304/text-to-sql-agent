"""The database user must be read-only, and the gateway must notice when it is not."""

import pytest

from gateway.engines.clickhouse import ClickHouseEngine
from gateway.errors import ConfigError, GatewayError
from gateway.guard.sql_guard import parse_select
from gateway.tests.conftest import DATABASE, create_reader, make_engine

USER = "gateway_test_other"
ROLE = "gateway_test_role"
T = f"{DATABASE}.fct_subscriptions"
NEW = f"{DATABASE}.x"


@pytest.fixture
def other_user(root):
    """A user and two roles without privileges, for a test to add some."""

    def clean():
        root.command(f"DROP USER IF EXISTS {USER}")
        root.command(f"DROP ROLE IF EXISTS {ROLE}, {ROLE}_inner")

    clean()
    create_reader(root, USER)
    root.command(f"CREATE ROLE {ROLE}, {ROLE}_inner")
    yield root.command
    clean()


def test_read_only_user_is_accepted(root):
    make_engine().verify_read_only()


def test_read_only_role_is_accepted(other_user):
    other_user(f"GRANT SELECT ON {DATABASE}.* TO {ROLE}")
    other_user(f"GRANT {ROLE} TO {USER}")
    make_engine(USER).verify_read_only()


@pytest.mark.parametrize("through_role", [False, True], ids=["direct", "nested role"])
@pytest.mark.parametrize(
    "privilege",
    [
        f"INSERT ON {DATABASE}.*",
        f"SELECT, ALTER DELETE ON {DATABASE}.*",
        f"ALTER UPDATE ON {T}",
        f"ALTER ADD COLUMN ON {T}",
        f"DROP TABLE ON {T}",
        f"TRUNCATE ON {T}",
        f"OPTIMIZE ON {T}",
        f"ALL ON {T}",
        f"CREATE TABLE ON {DATABASE}.*",
        f"CREATE VIEW ON {DATABASE}.*",
        "CREATE DATABASE ON *.*",
        "CREATE TEMPORARY TABLE ON *.*",
        "CREATE USER ON *.*",
        "SYSTEM ON *.*",
        "KILL QUERY ON *.*",
        "READ ON FILE",
        "READ ON URL",
        "WRITE ON S3",
    ],
)
def test_users_who_can_write_are_refused(other_user, privilege, through_role):
    if through_role:
        other_user(f"GRANT {privilege} TO {ROLE}_inner")
        other_user(f"GRANT {ROLE}_inner TO {ROLE}")
        other_user(f"GRANT {ROLE} TO {USER}")
    else:
        other_user(f"GRANT {privilege} TO {USER}")
    with pytest.raises(ConfigError, match="not read-only"):
        make_engine(USER).verify_read_only()


def test_user_who_can_pass_on_access_is_refused(other_user):
    other_user(f"GRANT SELECT ON {DATABASE}.* TO {USER} WITH GRANT OPTION")
    with pytest.raises(ConfigError, match="not read-only"):
        make_engine(USER).verify_read_only()


@pytest.mark.parametrize("readonly", [0, 2])
def test_user_who_can_change_settings_is_refused(root, other_user, readonly):
    create_reader(root, USER, readonly)
    other_user(f"GRANT SELECT ON {DATABASE}.* TO {USER}")
    with pytest.raises(ConfigError, match=f"readonly is {readonly}"):
        make_engine(USER).verify_read_only()


def test_user_with_other_rules_for_missing_values_is_refused(root, other_user):
    """Its answers would be wrong without an error."""
    other_user(f"CREATE USER OR REPLACE {USER} IDENTIFIED BY 'test' SETTINGS readonly = 1")
    with pytest.raises(ConfigError, match="join_use_nulls"):
        make_engine(USER).verify_read_only()


def test_the_administrator_is_refused(root):
    with pytest.raises(ConfigError, match="not read-only"):
        make_engine("default", "").verify_read_only()


@pytest.mark.parametrize(
    "sql",
    [
        f"INSERT INTO {T} (subscription_id) SELECT 'x'",
        f"ALTER TABLE {T} UPDATE status = 'x' WHERE 1",
        f"ALTER TABLE {T} ADD COLUMN x Int8",
        f"DELETE FROM {T} WHERE subscription_id = 's1'",
        f"TRUNCATE TABLE {T}",
        f"DROP TABLE {T}",
        f"RENAME TABLE {T} TO {NEW}",
        f"OPTIMIZE TABLE {T} FINAL",
        f"CREATE TABLE {NEW} (a Int8) ENGINE = Memory",
        "CREATE TEMPORARY TABLE x (a Int8)",
        f"CREATE VIEW {NEW} AS SELECT 1 AS a",
        "CREATE FUNCTION gateway_test_new AS (x) -> x",
        "CREATE USER gateway_test_new",
        "CREATE DATABASE gateway_test_new",
        f"DROP DATABASE {DATABASE}",
        f"GRANT INSERT ON {T} TO {DATABASE}_ro",
        "SET readonly = 0",
        "SYSTEM SHUTDOWN",
        "INSERT INTO FUNCTION file('gateway_test.csv', 'CSV', 'a Int8') SELECT 1",
        "SELECT * FROM file('/etc/passwd', 'LineAsString')",
        "SELECT * FROM url('http://127.0.0.1:8123/ping', 'LineAsString')",
        "SELECT 1 SETTINGS max_execution_time = 0, readonly = 0",
    ],
)
def test_database_refuses_writes_even_without_the_guard(root, sql):
    with pytest.raises(GatewayError, match="Not enough privileges|readonly mode"):
        make_engine().execute(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT sleep(0.1)",
        "SELECT hostName()",
        "SELECT name FROM system.settings",
        "SELECT * FROM numbers(10)",
        "SHOW GRANTS",
        "SELECT 1 SETTINGS max_execution_time = 29",
    ],
)
def test_guard_stops_what_the_database_allows_a_read_only_user(root, sql):
    """These work for a SELECT-only user, so nothing but the guard stops them."""
    make_engine().execute(sql)
    with pytest.raises(GatewayError):
        parse_select(sql, "clickhouse")


def test_slow_queries_are_stopped(root):
    with pytest.raises(GatewayError, match="(?i)timeout"):
        make_engine(timeout_seconds=1).execute("SELECT max(cityHash64(number)) FROM numbers(1e13)")


def test_columns_have_their_own_name(gateway):
    tables = "fct_subscriptions s JOIN fct_invoices i ON i.customer_id = s.customer_id"
    result = gateway.run(f"SELECT s.customer_id, i.`paid_on`, i.amount AS paid FROM {tables}")
    assert result.columns == ["customer_id", "paid_on", "paid"]
    gateway.run(f"SELECT a.customer_id FROM (SELECT i.customer_id, s.status FROM {tables}) AS a")


@pytest.mark.parametrize("alias", ["d", "m", "n", "s"])  # day, month, minute, second
def test_date_sub_with_a_short_table_name(gateway, alias):
    sql = f"SELECT date_sub(max({alias}.started_on), INTERVAL 1 MONTH) FROM fct_subscriptions {alias}"
    assert gateway.run(sql).rows == [["2026-01-11"]]
    sql = f"SELECT count(*) FROM fct_subscriptions {alias} WHERE date_add({alias}.started_on, INTERVAL 1 DAY) > '2026-02-11'"
    assert gateway.run(sql).rows == [[1]]


def test_errors_help_the_agent_and_hide_the_account_filter(gateway):
    with pytest.raises(GatewayError, match="nope") as error:
        gateway.run("SELECT nope FROM fct_subscriptions")
    assert "acme" not in str(error.value) and "version" not in str(error.value)


def test_a_server_that_is_down(root):
    with pytest.raises(GatewayError, match="unavailable"):
        ClickHouseEngine("127.0.0.1", 1, "x", "", 1).execute("SELECT 1")


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        # ClickHouse itself gives 0.02, 0.00 and an error.
        ("SELECT round(sum(mrr_amount) / 2645, 4) FROM fct_subscriptions", 0.0229),
        ("SELECT toDecimal64(1, 2) / toDecimal64(3, 2) > 0.3333", 1),
        ("SELECT 1 / (SELECT count(*) - 4 FROM fct_subscriptions)", None),
        ("SELECT sum(mrr_amount) / count(*) / 2 FROM fct_subscriptions", 7.5625),
        # ClickHouse itself gives 0 and '' to a row without a match.
        (
            "SELECT max(b.mrr_amount) FROM fct_subscriptions a "
            "LEFT JOIN fct_subscriptions b ON a.customer_id = 'nobody'",
            None,
        ),
        ("SELECT CAST(max(mrr_amount) AS Float64) FROM fct_subscriptions WHERE status = 'x'", None),
        # The column, not the alias of the same name.
        (
            "SELECT max(mrr_amount) AS mrr_amount FROM fct_subscriptions WHERE mrr_amount < 25",
            "20.00",
        ),
    ],
)
def test_calculates_like_standard_sql(gateway, sql, expected):
    assert gateway.run(sql).rows == [[expected]]


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        # The result called mrr_amount, not the column.
        ("SELECT -mrr_amount AS mrr_amount FROM fct_subscriptions ORDER BY mrr_amount", -30),
        # All parts of the UNION, not only the last one.
        ("SELECT 2 AS x UNION ALL SELECT 3 UNION ALL SELECT 1 ORDER BY x DESC", 3),
        ("SELECT 1 AS x UNION ALL SELECT 2 UNION ALL SELECT 3 ORDER BY x LIMIT 1", 1),
        ("SELECT * FROM (SELECT 3 AS x UNION ALL SELECT 2 ORDER BY 1 LIMIT 1) AS y", 2),
        ("WITH a AS (SELECT 3 AS x UNION ALL SELECT 2 ORDER BY x LIMIT 1) SELECT * FROM a", 2),
    ],
)
def test_sorts_like_standard_sql(gateway, sql, expected):
    rows = gateway.run(sql).rows
    assert float(rows[0][0]) == expected
    assert "LIMIT" not in sql or len(rows) == 1
