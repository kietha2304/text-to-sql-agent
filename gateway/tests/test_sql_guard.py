import pytest

from gateway.errors import GatewayError
from gateway.guard.sql_guard import parse_select

BLOCKED = [
    # Writes and schema changes
    "INSERT INTO t VALUES (1)",
    "INSERT INTO FUNCTION file('x.csv') SELECT 1",
    "UPDATE t SET a = 1",
    "DELETE FROM t",
    "MERGE INTO t USING s ON t.a = s.a WHEN MATCHED THEN DELETE",
    "REPLACE INTO t VALUES (1)",
    "CREATE TABLE x (a INT)",
    "CREATE TABLE x AS SELECT 1",
    "CREATE TEMPORARY TABLE x (a INT)",
    "CREATE VIEW v AS SELECT 1",
    "CREATE USER 'x'@'%'",
    "ALTER TABLE t ADD COLUMN b INT",
    "DROP TABLE t",
    "DROP DATABASE d",
    "TRUNCATE TABLE t",
    "RENAME TABLE t TO u",
    "EXCHANGE TABLES t AND u",
    "DETACH TABLE t",
    "ATTACH TABLE t",
    "OPTIMIZE TABLE t FINAL",
    "ALTER TABLE t DELETE WHERE 1",
    "ALTER TABLE t UPDATE a = 1 WHERE 1",
    "CREATE FUNCTION f AS (x) -> x",
    # Disguised writes
    "SELECT 1; DROP TABLE t",
    "SELECT 1; SELECT 2",
    "/* SELECT */ DELETE FROM t",
    "dElEtE fRoM t",
    "WITH a AS (SELECT 1) INSERT INTO t SELECT * FROM a",
    "WITH a AS (SELECT 1) DELETE FROM t WHERE a IN (SELECT * FROM a)",
    "WITH a AS (DELETE FROM t RETURNING *) SELECT * FROM a",
    "EXPLAIN ANALYZE INSERT INTO t SELECT 1",
    "SELECT 1 PARALLEL WITH DROP TABLE t",
    "SELECT * INTO x FROM t",
    "SELECT * FROM t INTO OUTFILE 's3://bucket/x'",
    # Commands, settings and variables
    "SET max_execution_time = 1000",
    "SELECT a FROM t SETTINGS max_execution_time = 1000",
    "SELECT * FROM (SELECT a FROM t SETTINGS max_execution_time = 1000)",
    "SELECT a FROM t FORMAT Null",
    "GRANT ALL ON t TO u",
    "REVOKE SELECT ON t FROM u",
    "CALL x()",
    "USE other_db",
    "KILL QUERY WHERE 1",
    "SYSTEM SHUTDOWN",
    "BACKUP TABLE t TO Disk('x', 'y')",
    "SHOW TABLES",
    "SELECT * FROM t FOR UPDATE",
    # External data, other databases and unsafe functions
    "SELECT * FROM file('/etc/passwd')",
    "SELECT * FROM url('http://x', 'CSV')",
    "SELECT * FROM s3('http://x/y.parquet')",
    "SELECT * FROM remote('x', 'a.b')",
    "SELECT * FROM merge('.*', '.*')",
    "SELECT * FROM numbers(1000000000)",
    "SELECT * FROM t FINAL",
    "SELECT * FROM t SAMPLE 0.1",
    "SELECT * FROM other_db.t",
    "SELECT * FROM catalog.other_db.t",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM system.users",
    "SELECT sleep(3)",
    "SELECT file('x')",
    "SELECT getSetting('x'), dictGet('d', 'a', 1), joinGet('t', 'a', 1)",
    "SELECT {name:String}",
    "SELECT @@version",
    # A function named, not called
    "SELECT * APPLY(sleep) FROM t",
    "SELECT COLUMNS('a') APPLY(sleep) FROM t",
    "SELECT arrayMap(sleep, [1])",
    "SELECT arrayFilter(sleep, [1])",
    "SELECT arraySum(sleep, [1])",
    "SELECT arraySort(sleep, [1])",
    # Quotes that ClickHouse sees and the parser does not
    "SELECT ‘+'’, a FROM secrets -- '",
    'SELECT “+"”, a FROM secrets -- "',
    "SELECT 1 AS “a”",
    "SELECT 1 − 1",
    "SELECT some_unknown_function(1)",
    # Nothing to run
    "",
    "-- just a comment",
    "not sql at all",
    # Parts that are not a SELECT
    "1 UNION ALL SELECT 1",
    "SELECT 1 UNION ALL (1)",
    "WITH a AS (1) SELECT * FROM a",
    # Too large, or shaped to crash the parser
    "SELECT array_generate()",
    "SELECT " + "(" * 5000 + "1" + ")" * 5000,
    "SELECT '" + "x" * 60_000 + "'",
]

ALLOWED = [
    "SELECT 1",
    "SELECT a, count(DISTINCT b) FROM t WHERE c = 'x' GROUP BY a HAVING count(*) > 1 ORDER BY 2 DESC LIMIT 5",
    "WITH a AS (SELECT * FROM t) SELECT * FROM a JOIN t ON a.id = t.id",
    "SELECT * FROM (SELECT * FROM t) AS x",
    "SELECT a FROM t UNION ALL SELECT b FROM u",
    "SELECT date_trunc('month', d), row_number() OVER (PARTITION BY a ORDER BY b) FROM t",
    "SELECT CASE WHEN a > 1 THEN 'x' ELSE 'y' END, coalesce(b, 0) FROM t",
    "SELECT 1;",
    "SELECT toStartOfWeek(d, 1), addMonths(d, -1), dateDiff('day', d, today()) FROM t",
    "SELECT uniqExact(a), countIf(b > 1), quantileExactInclusive(0.5)(b), argMax(a, b) FROM t",
    # Risky words that are only text or names
    "SELECT 'DELETE FROM t; DROP TABLE t' AS note FROM t",
    "SELECT updated_at, deleted, created_by FROM t",
    "SELECT 1 -- DROP TABLE t",
    "SELECT 'Tết ‘2026’' AS \"Tháng\", a AS `Số đơn` FROM t",
]


@pytest.mark.parametrize("sql", BLOCKED, ids=lambda sql: sql[:60])
def test_blocked(sql):
    with pytest.raises(GatewayError):
        parse_select(sql, "clickhouse")


@pytest.mark.parametrize("sql", ALLOWED)
def test_allowed(sql):
    parse_select(sql, "clickhouse")
