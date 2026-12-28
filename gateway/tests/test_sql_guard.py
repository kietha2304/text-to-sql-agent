import pytest

from gateway.errors import GatewayError
from gateway.guard.sql_guard import parse_select

BLOCKED = [
    # Writes and schema changes
    "INSERT INTO t VALUES (1)",
    "INSERT OVERWRITE t SELECT 1",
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
    # Disguised writes
    "SELECT 1; DROP TABLE t",
    "SELECT 1; SELECT 2",
    "/* SELECT */ DELETE FROM t",
    "dElEtE fRoM t",
    "WITH a AS (SELECT 1) INSERT INTO t SELECT * FROM a",
    "WITH a AS (SELECT 1) DELETE FROM t WHERE a IN (SELECT * FROM a)",
    "WITH a AS (DELETE FROM t RETURNING *) SELECT * FROM a",
    "EXPLAIN ANALYZE INSERT INTO t SELECT 1",
    "SUBMIT TASK AS INSERT INTO t SELECT 1",
    "SELECT * INTO x FROM t",
    "SELECT * FROM t INTO OUTFILE 's3://bucket/x'",
    # Commands, settings and variables
    "SET query_timeout = 1000",
    "SET PASSWORD = PASSWORD('x')",
    "GRANT ALL ON t TO USER u",
    "REVOKE SELECT ON t FROM USER u",
    "CALL x()",
    "USE other_db",
    "KILL 1",
    "SHOW TABLES",
    "ADMIN SET FRONTEND CONFIG ('a' = 'b')",
    "LOAD LABEL x (DATA INFILE('x') INTO TABLE t)",
    "REFRESH MATERIALIZED VIEW v",
    "SELECT * FROM t FOR UPDATE",
    # External data, other databases and unsafe functions
    "SELECT * FROM FILES('path' = 's3://bucket/x', 'format' = 'parquet')",
    "SELECT * FROM TABLE(FILES('path' = 's3://bucket/x'))",
    "SELECT * FROM generate_series(1, 1000000000)",
    "SELECT * FROM other_db.t",
    "SELECT * FROM catalog.other_db.t",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM t [_META_]",
    "SELECT sleep(1000)",
    "SELECT some_unknown_function(1)",
    # Nothing to run
    "",
    "-- just a comment",
    "not sql at all",
    # Parts that are not a SELECT
    "1 UNION ALL SELECT 1",
    "SELECT 1 UNION ALL (1)",
    "WITH a AS (1) SELECT * FROM a",
    # MySQL-style hints and variables
    "SELECT /*+ SET_VAR(query_timeout = 9999) */ 1",
    "SELECT @@version",
    "SELECT @a := 1",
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
    # Risky words that are only text or names
    "SELECT 'DELETE FROM t; DROP TABLE t' AS note FROM t",
    "SELECT updated_at, deleted, created_by FROM t",
    "SELECT 1 -- DROP TABLE t",
]


@pytest.mark.parametrize("sql", BLOCKED, ids=lambda sql: sql[:60])
def test_blocked(sql):
    with pytest.raises(GatewayError):
        parse_select(sql, "starrocks")


@pytest.mark.parametrize("sql", ALLOWED)
def test_allowed(sql):
    parse_select(sql, "starrocks")


def test_mysql_executable_comments_are_dropped():
    # MySQL-style servers can run the text inside /*! */.
    query = parse_select("SELECT 1 /*! INTO OUTFILE '/tmp/x' */", "starrocks")
    assert query.sql("starrocks", comments=False) == "SELECT 1"
