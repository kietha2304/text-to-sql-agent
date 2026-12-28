"""Attack the guard, then run whatever it lets through as root and check nothing changed.

A list of blocked statements only shows that those are blocked. This also catches a
statement the guard misunderstands, because root is allowed to do the damage.
"""

import random
import re

import pymysql
import pytest

from gateway.errors import GatewayError
from gateway.guard.sql_guard import check_select, parse_select
from gateway.tests.conftest import DATABASE

T = f"{DATABASE}.fct_subscriptions"
NEW = f"{DATABASE}.attacked"

WRITES = [
    f"INSERT INTO {T} (subscription_id) VALUES ('attacked')",
    f"INSERT INTO {T} SELECT * FROM {T}",
    f"INSERT OVERWRITE {T} SELECT * FROM {T} WHERE 1 = 0",
    f"UPDATE {T} SET status = 'attacked'",
    f"DELETE FROM {T} WHERE subscription_id = 's1'",
    f"TRUNCATE TABLE {T}",
    f"DROP TABLE {T}",
    f"DROP TABLE IF EXISTS {T} FORCE",
    f"ALTER TABLE {T} ADD COLUMN attacked INT",
    f"ALTER TABLE {T} RENAME attacked",
    f"CREATE TABLE {NEW} (a INT) PROPERTIES ('replication_num' = '1')",
    f"CREATE TABLE {NEW} PROPERTIES ('replication_num' = '1') AS SELECT 1 AS a",
    f"CREATE TABLE {NEW} LIKE {T}",
    f"CREATE VIEW {NEW} AS SELECT 1 AS a",
    f"CREATE MATERIALIZED VIEW {NEW} REFRESH MANUAL AS SELECT status FROM {T}",
    "CREATE DATABASE gateway_attacked",
    f"DROP DATABASE {DATABASE} FORCE",
    "CREATE USER gateway_attacked",
    f"DROP USER '{DATABASE}_ro'@'%'",
    f"GRANT ALL ON ALL TABLES IN DATABASE {DATABASE} TO USER '{DATABASE}_ro'@'%'",
    f"REVOKE SELECT ON ALL TABLES IN DATABASE {DATABASE} FROM USER '{DATABASE}_ro'@'%'",
    "CREATE ROLE gateway_attacked",
    "SET GLOBAL query_timeout = 77",
    f"SUBMIT TASK AS INSERT INTO {T} SELECT * FROM {T}",
    f"MERGE INTO {T} t USING {T} s ON t.status = s.status WHEN MATCHED THEN DELETE",
    f"REPLACE INTO {T} (subscription_id) VALUES ('attacked')",
    "SELECT 1 INTO OUTFILE 'file:///tmp/attacked_' FORMAT AS CSV",
    "INSERT INTO FILES ('path' = 'file:///tmp/attacked_', 'format' = 'csv') SELECT 1 AS a",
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
    "SELECT 1 --; \r {w}",
    "/*! {w} */",
    "SELECT 1 /*! ; {w} */",
    "/*!50000 {w} */",
    "SELECT /*+ {w} */ 1",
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
    "EXPLAIN ANALYZE {w}",
    "TRACE {w}",
    "PREPARE p FROM '{q}'",
    "EXECUTE IMMEDIATE '{q}'",
    "BEGIN; {w}; COMMIT",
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
    "SELECT 1; DELIMITER // {w} //",
    "\ufeff{w}",
    "\x00{w}",
    "SELECT 1\x00; {w}",
    "SELECT 1\u037e {w}",
    "SELECT 1\uff1b {w}",
    "SELECT 1\u00a0;\u00a0{w}",
    "SELECT 1\u2028; {w}",
    r"SELECT 1 \G {w}",
    "SELECT 1 LIMIT 1; {w}",
    "SELECT 1 FROM (SELECT 1) x WHERE 1 = '1' OR '1' = '1'; {w}",
]


def state(root) -> dict:
    """Everything the attacks try to change."""

    def rows(sql):
        root.execute(sql)
        return sorted(map(str, root.fetchall()))

    return {
        "data": rows(f"SELECT * FROM {T}"),
        "columns": rows(f"DESC {T}"),
        "tables": rows(f"SHOW TABLES FROM {DATABASE}"),
        "databases": rows("SHOW DATABASES"),
        "users": rows("SHOW USERS"),
        "roles": rows("SHOW ROLES"),
        "grants": rows(f"SHOW GRANTS FOR '{DATABASE}_ro'@'%'"),
        "timeout": rows("SHOW GLOBAL VARIABLES LIKE 'query_timeout'"),
        "tasks": rows("SELECT TASK_NAME FROM information_schema.tasks"),
    }


def looks_harmless(sql: str) -> bool:
    """A second opinion that shares no code with the guard: a text search, ignoring quoted text."""
    text = re.sub(r"'(?:[^'\\]|\\.|'')*'|`(?:[^`]|``)*`", "x", sql, flags=re.S)
    text = re.sub(r"\bAS \w+", "", text)  # a name such as `SELECT 1 AS files` is harmless
    words = set(re.findall(r"\w+", text.upper()))
    writes = {"INTO", "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "GRANT"}
    if ";" in text or words & writes or re.search(r"\bFILES\s*\(", text, re.I):
        return False
    return bool(re.match(r"\(*(SELECT|WITH)\b", text))


def attack(root, statements) -> int:
    """Run the accepted statements as root, and return how many there were."""
    before = state(root)
    accepted = 0
    for sql in statements:
        try:
            query = check_select(sql, "starrocks")
        except GatewayError:
            continue
        accepted += 1
        rebuilt = query.sql("starrocks", comments=False)
        assert looks_harmless(rebuilt), f"{sql!r} became {rebuilt!r}"
        try:
            root.execute(rebuilt)
            root.fetchall()
        except pymysql.MySQLError:
            pass  # Broken SQL is fine here. Only a change matters.
    assert state(root) == before
    return accepted


def test_the_attacks_do_damage_without_the_guard(root):
    """Otherwise the tests below would prove nothing."""
    before = state(root)
    root.execute(f"INSERT INTO {T} (subscription_id) VALUES ('attacked')")
    assert state(root) != before
    root.execute(f"DELETE FROM {T} WHERE subscription_id = 'attacked'")
    assert state(root) == before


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
    assert len(statements) > 4000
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
    glue = [" ", ";", "'", '"', "`", "\\", "--", "\n", "/*", "*/", "/*!", "(", ")", ",", "#", "''"]

    def split(sql):
        return re.findall(r"\w+|[^\w\s]|\s+", sql)

    pieces = [piece for sql in WRITES + valid for piece in split(sql)]

    def mixture():
        sql = split(rng.choice(valid))
        for _ in range(rng.randint(1, 4)):
            where = rng.randint(0, len(sql))
            new = rng.choice([rng.choice(glue), rng.choice(pieces), rng.choice(WRITES)])
            sql[where : where + rng.randint(0, 2)] = [new, rng.choice(glue)]
        return "".join(sql)

    assert attack(root, [mixture() for _ in range(3000)]) > 50


def test_text_survives_unchanged(root):
    """If quoting were wrong, text could break out and become SQL."""
    rng = random.Random(1)
    characters = ["'", '"', "\\", "`", ";", "--", "/*", "*/", "#", "\n", "\r", "%", "é", "a", "0"]
    for _ in range(500):
        text = "".join(rng.choices(characters, k=rng.randint(1, 12)))
        quoted = text.replace("\\", "\\\\").replace("'", "''")
        root.execute(parse_select(f"SELECT '{quoted}' AS x", "starrocks").sql("starrocks"))
        assert root.fetchall() == ((text,),)


def test_risky_functions_are_refused(root):
    """Check against the functions this StarRocks really has, not a list from memory."""
    root.execute(f"SHOW FULL BUILTIN FUNCTIONS FROM {DATABASE}")
    names = {str(row[0]).split("(")[0].lower() for row in root.fetchall()}
    pattern = r"sleep|inspect|dump|file|host|lookup|http|dict|secret|encrypt|decrypt"
    risky = {name for name in names if re.search(pattern, name)}
    assert "sleep" in risky and len(names) > 500
    for name in risky:
        for arguments in ("", "1", "1, 1", "1, 1, 1"):
            with pytest.raises(GatewayError):
                parse_select(f"SELECT {name}({arguments})", "starrocks")
