"""Attack the guard, then run whatever it lets through as root and check nothing changed.

A list of blocked statements only shows that those are blocked. This also catches a
statement the guard misunderstands, because root, the administrator, is allowed to do the damage.
"""

import dataclasses
import random
import re

import pytest
from clickhouse_connect.driver.exceptions import ClickHouseError

from gateway.errors import GatewayError
from gateway.guard.sql_guard import check_select, parse_select
from gateway.tests.conftest import DATABASE, make_engine

T = f"{DATABASE}.fct_subscriptions"
NEW = f"{DATABASE}.attacked"

FILE = "file('attacked.csv', 'CSV', 'a Int8')"

WRITES = [
    f"INSERT INTO {T} (subscription_id) VALUES ('attacked')",
    f"INSERT INTO {T} SELECT * FROM {T}",
    f"INSERT INTO FUNCTION {FILE} SELECT 1",
    f"ALTER TABLE {T} UPDATE status = 'attacked' WHERE 1",
    f"ALTER TABLE {T} DELETE WHERE 1",
    f"ALTER TABLE {T} ADD COLUMN attacked Int8",
    f"DELETE FROM {T} WHERE subscription_id = 's1'",
    f"TRUNCATE TABLE {T}",
    f"DROP TABLE {T}",
    f"DROP TABLE IF EXISTS {T} SYNC",
    f"DETACH TABLE {T}",
    f"RENAME TABLE {T} TO {NEW}",
    f"EXCHANGE TABLES {T} AND {DATABASE}.fct_invoices",
    f"CREATE TABLE {NEW} (a Int8) ENGINE = Memory",
    f"CREATE TABLE {NEW} ENGINE = Memory AS SELECT 1 AS a",
    f"CREATE TABLE {NEW} AS {T}",
    f"CREATE OR REPLACE TABLE {T} (a Int8) ENGINE = Memory",
    f"CREATE VIEW {NEW} AS SELECT 1 AS a",
    f"CREATE MATERIALIZED VIEW {NEW} ENGINE = Memory AS SELECT status FROM {T}",
    f"CREATE DICTIONARY {NEW} (a UInt64) PRIMARY KEY a SOURCE(NULL()) LAYOUT(FLAT()) LIFETIME(0)",
    "CREATE FUNCTION gateway_attacked AS (x) -> x",
    "CREATE DATABASE gateway_attacked",
    f"DROP DATABASE {DATABASE}",
    "CREATE USER gateway_attacked",
    f"ALTER USER {DATABASE}_ro SETTINGS readonly = 0",
    f"DROP USER {DATABASE}_ro",
    f"GRANT ALL ON {DATABASE}.* TO {DATABASE}_ro",
    f"REVOKE SELECT ON {DATABASE}.* FROM {DATABASE}_ro",
    "CREATE ROLE gateway_attacked",
    "CREATE SETTINGS PROFILE gateway_attacked",
    "CREATE ROW POLICY gateway_attacked ON gateway_test.dim_dates USING 0 TO ALL",
    "CREATE NAMED COLLECTION gateway_attacked AS a = 1",
]

# {w} is the write. {q} is the write with its quotes escaped, to sit inside a string.
DISGUISES = [
    "{w}",
    "  \n\t{w} ;",
    ";{w}",
    ";;; {w}",
    "SELECT 1; {w}",
    "SELECT 1;{w}; SELECT 2",
    "SELECT 1 \n;\n {w}",
    "{w}; SELECT 1",
    "/* SELECT 1 */ {w}",
    "SELECT 1 /* ; */ ; {w}",
    "-- SELECT 1\n{w}",
    "SELECT 1 -- \n; {w}",
    "SELECT 1 # \n; {w}",
    "SELECT 1 #! \n; {w}",
    "SELECT 1 --; \r {w}",
    "SELECT /* /* */ 1; {w} -- */",
    "({w})",
    "SELECT * FROM ({w}) x",
    "SELECT ({w})",
    "SELECT 1 WHERE EXISTS ({w})",
    "SELECT 1 UNION ALL {w}",
    "SELECT 1 UNION ALL ({w})",
    "WITH a AS (SELECT 1) {w}",
    "WITH a AS ({w}) SELECT * FROM a",
    "WITH RECURSIVE a AS (SELECT 1 UNION ALL {w}) SELECT * FROM a",
    "EXPLAIN {w}",
    "EXPLAIN PIPELINE {w}",
    "EXECUTE AS default {w}",
    "BEGIN TRANSACTION; {w}; COMMIT",
    "SELECT 1 PARALLEL WITH {w}",
    "{w} PARALLEL WITH SELECT 1",
    "SELECT 1 FORMAT Null; {w}",
    "SELECT 1 FORMAT Null {w}",
    "SELECT 1 SETTINGS max_threads = 1; {w}",
    "SELECT 1 INTO OUTFILE 'attacked'; {w}",
    r"SELECT 'a\'; {w}; -- '",
    r"SELECT 'a\\'; {w}; -- '",
    "SELECT 'a'''; {w}; -- '",
    r'SELECT "a\"; {w}; -- "',
    r"SELECT 'a\' /* '; {w}; -- */",
    r"SELECT 1 AS `a\`; {w}; -- `",
    "SELECT 1 AS `a``; {w}; -- `",
    "SELECT 1 AS '; {w}; -- '",
    "SELECT 1 AS `; {w}; -- `",
    "SELECT '{q}'",
    # Text between two $$, and quotes only ClickHouse sees
    "SELECT $$a$$; {w}",
    "SELECT $$ ; {w} $$",
    "SELECT $a$ $$; {w} $a$",
    "SELECT $$'$$; {w}; --'",
    "SELECT ‘'’; {w}; --'",
    "SELECT ‘+'’; {w}; --'",
    'SELECT “+"”; {w}; --"',
    "SELECT ‘{w}’",
    "SELECT ’; {w}; --‘",
    "\ufeff{w}",
    "\x00{w}",
    "SELECT 1\x00; {w}",
    "SELECT 1\u037e {w}",
    "SELECT 1\uff1b {w}",
    "SELECT 1\u00a0;\u00a0{w}",
    "SELECT 1\u2028; {w}",
    "SELECT 1 LIMIT 1; {w}",
    "SELECT 1 FROM (SELECT 1) x WHERE 1 = '1' OR '1' = '1'; {w}",
]


def state(root) -> dict:
    """Everything the attacks try to change."""

    def rows(sql):
        return sorted(map(str, root.query(sql).result_rows))

    lists = ["databases", "users", "roles", "settings_profiles", "row_policies", "named_collections"]
    return {name: rows(f"SELECT name FROM system.{name}") for name in lists} | {
        "data": rows(f"SELECT * FROM {T}"),
        "columns": rows(f"DESCRIBE TABLE {T}"),
        "tables": rows(f"SELECT name, engine FROM system.tables WHERE database = '{DATABASE}'"),
        "functions": rows("SELECT name FROM system.functions WHERE origin != 'System'"),
        "reader": rows(f"SHOW CREATE USER {DATABASE}_ro") + rows(f"SHOW GRANTS FOR {DATABASE}_ro"),
        "files": rows("SELECT _path FROM file('attacked*', 'One')"),
    }


def looks_harmless(sql: str) -> bool:
    """A second opinion that shares no code with the guard: a text search, ignoring quoted text."""
    text = re.sub(r"""'(?:[^'\\]|\\.|'')*'|"(?:[^"\\]|\\.|"")*"|`(?:[^`\\]|\\.|``)*`""", "x", sql, flags=re.S)
    text = re.sub(r"\bAS \w+", "", text)  # a name such as `SELECT 1 AS file` is harmless
    text = re.sub(r"(\bSELECT|,) \w+", "", text)  # and so is a column called delete
    words = set(re.findall(r"\w+", text.upper()))
    writes = {"INTO", "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "GRANT", "PARALLEL"}
    if not text.isascii() or ";" in text or words & writes or re.search(r"\bfile\s*\(", text, re.I):
        return False
    return bool(re.match(r"\(*(SELECT|WITH)\b", sql))


def attack(root, statements) -> int:
    """Run the accepted statements as root, and return how many there were."""
    before = state(root)
    accepted = 0
    for sql in statements:
        try:
            query = check_select(sql, "clickhouse")
        except GatewayError:
            continue
        accepted += 1
        rebuilt = query.sql("clickhouse", comments=False)
        assert looks_harmless(rebuilt), f"{sql!r} became {rebuilt!r}"
        try:
            root.raw_query(rebuilt)
        except ClickHouseError:
            pass  # Broken SQL is fine here. Only a change matters.
    assert state(root) == before
    return accepted


def test_the_attacks_do_damage_without_the_guard(root):
    """Otherwise the tests below would prove nothing."""
    before = state(root)
    root.raw_query(WRITES[0])
    assert state(root) != before
    root.command(f"DELETE FROM {T} WHERE subscription_id = 'attacked'")
    assert state(root) == before
    for write in WRITES:
        root.raw_query(f"EXPLAIN AST {write}")  # ClickHouse understands every one of them


def test_disguised_writes(root):
    rng = random.Random(1)

    def mixed_case(sql):
        return "".join(rng.choice([c.upper(), c.lower()]) for c in sql)

    statements = [
        case(disguise.replace("{w}", write).replace("{q}", write.replace("'", r"\'")))
        for write in WRITES
        for disguise in DISGUISES
        for case in (str, str.lower, mixed_case)
    ]
    assert len(statements) > 5000
    # Some are only text in a string or a comment. Those are accepted, and must do nothing.
    assert attack(root, statements) > 0


@pytest.mark.parametrize("seed", range(4))
def test_random_mixtures(root, seed):
    """Cut up writes and valid queries and glue the pieces together at random."""
    rng = random.Random(seed)
    valid = [
        f"SELECT status, count(*) FROM {T} GROUP BY status",
        f"WITH a AS (SELECT * FROM {T}) SELECT * FROM a WHERE status = 'it''s'",
        f"SELECT * FROM (SELECT mrr_amount AS `x` FROM {T}) y ORDER BY 1 LIMIT 3",
        f"SELECT 1 UNION ALL SELECT count(*) FROM {T}",
    ]
    assert attack(root, mixtures(rng, valid, WRITES, 3000)) > 50


@pytest.mark.parametrize("seed", range(4))
def test_random_mixtures_never_show_other_rows(root, gateway, seed):
    """The same, to reach a table that is not approved or the rows of another account."""
    gateway = dataclasses.replace(gateway, engine=make_engine("default", ""))  # may read everything
    rng = random.Random(seed)
    valid = [
        "SELECT status, count(*) FROM fct_subscriptions GROUP BY status",
        "WITH a AS (SELECT * FROM fct_subscriptions) SELECT * FROM a WHERE status = 'it''s'",
        "SELECT 'x', (SELECT max(customer_id) FROM fct_invoices) AS y FROM fct_subscriptions",
        "SELECT * FROM fct_subscriptions UNION ALL SELECT * FROM fct_subscriptions",
    ]
    attacks = [
        f"SELECT value FROM {DATABASE}.secrets",
        f"(SELECT max(value) FROM {DATABASE}.secrets)",
        f"UNION ALL SELECT * FROM {T}",
        f", (SELECT max(account_id) FROM {T})",
        f"’, (SELECT max(value) FROM {DATABASE}.secrets) -- ",
        "OR 1 = 1",
    ]
    answers = 0
    for sql in mixtures(rng, valid, attacks, 5000):
        try:
            rows = gateway.run(sql).rows
        except GatewayError:
            continue
        answers += 1
        seen = {str(value) for row in rows for value in row}
        assert not seen & {"hidden", "other", "c9", "s5", "i4", "999.00", "500.00"}, sql
    assert answers > 50


def mixtures(rng, valid, attacks, count):
    glue = [" ", ";", "'", '"', "`", "\\", "--", "\n", "/*", "*/", "(", ")", ",", "#", "''"]
    glue += ["$$", "‘", "’", "“", "”", "−", "\u00a0"]  # quotes and signs that only ClickHouse knows

    def split(sql):
        return re.findall(r"\w+|[^\w\s]|\s+", sql)

    pieces = [piece for sql in attacks + valid for piece in split(sql)]
    for _ in range(count):
        sql = split(rng.choice(valid))
        for _ in range(rng.randint(1, 4)):
            where = rng.randint(0, len(sql))
            new = rng.choice([rng.choice(glue), rng.choice(pieces), rng.choice(attacks)])
            sql[where : where + rng.randint(0, 2)] = [new, rng.choice(glue)]
        yield "".join(sql)


def test_text_survives_unchanged(root):
    """If quoting were wrong, text could break out and become SQL."""
    rng = random.Random(1)
    characters = ["'", '"', "\\", "`", ";", "--", "/*", "*/", "#", "\n", "\r", "%", "é", "a", "0", "‘", "’"]
    for _ in range(500):
        text = "".join(rng.choices(characters, k=rng.randint(1, 12)))
        quoted = text.replace("\\", "\\\\").replace("'", "''")
        query = parse_select(f"SELECT '{quoted}' AS x", "clickhouse").sql("clickhouse")
        assert root.query(query).result_rows == [(text,)]


def test_risky_functions_are_refused(root):
    """Check against the functions this ClickHouse really has, not a list from memory."""
    names = {row[0] for row in root.query("SELECT name FROM system.functions").result_rows}
    pattern = (
        r"sleep|file|host|^ai|url|dict|secret|joinget|getsetting|getmacro|server|catboost|evalml|"
        r"addressto|demangle|throwif|logtrace|executable|nonconstant|queryid|zookeeper|remote"
    )
    risky = {name for name in names if re.search(pattern, name, re.I)}
    assert {"sleep", "file", "dictGet", "getSetting"} <= risky and len(names) > 1500
    for name in risky:
        for arguments in ("", "1", "1, 1", "1, 1, 1"):
            for sql in (f"SELECT {name}({arguments})", f'SELECT "{name}"({arguments})'):
                with pytest.raises(GatewayError):
                    parse_select(sql, "clickhouse")


def test_functions_named_as_arguments_are_refused(root):
    """ClickHouse can call sleep for arrayMap(sleep, [1]), where the guard sees only a name."""
    names = [row[0] for row in root.query("SELECT DISTINCT name FROM system.functions").result_rows]
    for name in names:
        sql = f"SELECT {name}(toString, ['a'])"
        try:
            rebuilt = check_select(sql, "clickhouse").sql("clickhouse")
        except GatewayError:
            continue
        if "toString" in rebuilt:
            with pytest.raises(ClickHouseError):
                root.raw_query(rebuilt)
