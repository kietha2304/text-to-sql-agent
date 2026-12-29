"""Allow a single read-only SELECT over approved tables, and nothing else.

The SQL is parsed into a syntax tree and checked there. Searching the text for
words like DELETE would block harmless queries and miss disguised ones.
"""

import sqlglot
from sqlglot import exp
from sqlglot.tokens import TokenType

from gateway.errors import GatewayError

# Statements that write, change settings or run commands. Checked at every
# level because a write can hide inside a CTE on some platforms.
FORBIDDEN = {
    exp.DML: "INSERT, UPDATE, DELETE and MERGE",
    exp.DDL: "CREATE and other schema changes",
    exp.Drop: "DROP",
    exp.Alter: "ALTER",
    exp.TruncateTable: "TRUNCATE",
    exp.Command: "commands",
    exp.Set: "SET",
    exp.Into: "SELECT INTO",
    exp.Lock: "row locks",
    exp.Hint: "query hints",
    exp.Parameter: "variables",
    exp.SessionParameter: "variables",
    exp.Placeholder: "placeholders",
    # These run any function named in them, so they would get around the list below.
    (exp.Apply, exp.Transform, exp.ArrayFilter, exp.ArraySum): "APPLY, arrayMap or the like",
}

# Functions sqlglot does not know are refused unless listed here, in capitals. This keeps out
# functions that sleep, read files or call a network. Add safe ones as needed.
ALLOWED_FUNCTIONS = {
    # Dates and times
    "ADDDAYS", "ADDHOURS", "ADDMINUTES", "ADDMONTHS", "ADDQUARTERS", "ADDSECONDS", "ADDWEEKS",
    "ADDYEARS", "AGE", "DATENAME", "FROMUNIXTIMESTAMP", "NOW", "SUBTRACTDAYS", "SUBTRACTHOURS",
    "SUBTRACTMINUTES", "SUBTRACTMONTHS", "SUBTRACTQUARTERS", "SUBTRACTSECONDS", "SUBTRACTWEEKS",
    "SUBTRACTYEARS", "TODATE", "TODATE32", "TODATETIME", "TODATETIME64", "TODAY", "TODAYOFMONTH",
    "TODAYOFYEAR", "TOHOUR", "TOINTERVALDAY", "TOINTERVALHOUR", "TOINTERVALMINUTE",
    "TOINTERVALMONTH", "TOINTERVALQUARTER", "TOINTERVALSECOND", "TOINTERVALWEEK", "TOINTERVALYEAR",
    "TOLASTDAYOFMONTH", "TOLASTDAYOFWEEK", "TOMINUTE", "TOMONTH", "TOQUARTER", "TOSECOND",
    "TOSTARTOFINTERVAL", "TOSTARTOFISOYEAR", "TOSTARTOFWEEK", "TOTIMEZONE", "TOUNIXTIMESTAMP",
    "TOWEEK", "TOYEAR", "TOYEARWEEK", "TOYYYYMM", "TOYYYYMMDD", "YESTERDAY",
    # Numbers and missing values
    "ASSUMENOTNULL", "CLAMP", "IFNOTFINITE", "INTDIV", "INTDIVORZERO", "ISFINITE", "ISNOTNULL",
    "ISNULL", "MODULO", "MULTIIF", "ROUNDBANKERS", "TODECIMAL128", "TODECIMAL64", "TOFLOAT64",
    "TOFLOAT64ORNULL", "TOINT32", "TOINT64", "TOINT64ORNULL", "TONULLABLE",
    # Text
    "ARRAYSTRINGCONCAT", "EMPTY", "EXTRACT", "LENGTHUTF8", "LOWERUTF8", "MULTISEARCHANY", "NOTEMPTY",
    "POSITIONCASEINSENSITIVE", "REPLACEALL", "REPLACEONE", "REPLACEREGEXPALL", "SUBSTRINGUTF8",
    "TOSTRING", "UPPERUTF8",
    # Window functions, and one that MetricFlow uses for conversion rates
    "GENERATEUUIDV4", "LAGINFRAME", "LEADINFRAME",
}  # fmt: skip

MAX_LENGTH = 50_000  # characters

TABLE_PARTS = {"this", "db", "catalog", "alias", "joins"}
QUOTED = {TokenType.STRING, TokenType.IDENTIFIER, TokenType.HEREDOC_STRING}


def parse_select(sql: str, dialect: str) -> exp.Query:
    """Return the parsed query, or raise GatewayError if it is not a plain SELECT."""
    query = check_select(sql, dialect)
    for table in query.find_all(exp.Table):
        if table.args.get("db") or table.args.get("catalog"):
            raise GatewayError(f"Use the table name on its own, not {table.sql()}.")
    return query


def check_select(sql: str, dialect: str) -> exp.Query:
    """The checks for any SQL sent to the database, whether or not tables have a prefix."""
    if len(sql) > MAX_LENGTH:
        raise GatewayError(f"The SQL is longer than {MAX_LENGTH} characters.")
    try:
        tokens = sqlglot.tokenize(sql, read=dialect)
        statements = [s for s in sqlglot.parse(sql, read=dialect) if s is not None]
    except Exception as error:  # Some malformed SQL crashes the parser. Refuse that too.
        raise GatewayError(f"The SQL could not be parsed: {error}") from error

    # ClickHouse reads \u2018 and \u2019 as quotes, and sqlglot reads them as letters. Left as they are,
    # they could hide a part of the query from the checks below.
    for token in tokens:
        if token.token_type not in QUOTED and not token.text.isascii():
            raise GatewayError(f'Put names with special letters in double quotes: "{token.text}".')

    if len(statements) != 1:
        raise GatewayError("Send exactly one SELECT statement.")
    query = statements[0]
    if not isinstance(query, (exp.Select, exp.SetOperation)):
        raise GatewayError("Only SELECT statements are allowed.")

    for node in query.walk():
        for kind, label in FORBIDDEN.items():
            if isinstance(node, kind):
                raise GatewayError(f"Only plain SELECT statements are allowed, not {label}.")
        if isinstance(node, exp.Anonymous) and node.name.upper() not in ALLOWED_FUNCTIONS:
            raise GatewayError(f"The function {node.name.upper()} is not allowed.")
        if isinstance(node, exp.Query) and (node.args.get("settings") or node.args.get("format")):
            raise GatewayError("Leave out SETTINGS and FORMAT.")
        if isinstance(node, exp.SetOperation):
            check_query(node.this)
            check_query(node.expression)
        if isinstance(node, exp.CTE):
            check_query(node.this)
        if isinstance(node, (exp.From, exp.Join)):
            check_source(node.this)
        if isinstance(node, exp.Table):
            check_table(node)
    return query


def check_query(part: exp.Expression) -> None:
    """Each side of a UNION and each CTE must be a SELECT too."""
    while isinstance(part, exp.Subquery):
        part = part.this
    if not isinstance(part, (exp.Select, exp.SetOperation)):
        raise GatewayError("Only SELECT statements are allowed.")


def check_source(source: exp.Expression) -> None:
    if not isinstance(source, (exp.Table, exp.Subquery, exp.Unnest, exp.Lateral)):
        raise GatewayError("Only tables and subqueries can be used in FROM and JOIN.")


def check_table(table: exp.Table) -> None:
    if not isinstance(table.this, exp.Identifier):
        raise GatewayError("Table functions are not allowed.")
    extras = [key for key, value in table.args.items() if value and key not in TABLE_PARTS]
    if extras:
        raise GatewayError(f"Unsupported option on table {table.name}: {', '.join(extras)}.")


def physical_tables(query: exp.Query) -> list[exp.Table]:
    """Tables that are read from the database, leaving out references to CTEs."""
    return [table for table in query.find_all(exp.Table) if not _is_cte_reference(table)]


def _is_cte_reference(table: exp.Table) -> bool:
    """Whether a CTE with this exact name is visible where the table is used.

    Visibility matters: a CTE inside one subquery must not make the same name
    look safe somewhere else in the query.
    """
    child: exp.Expression = table
    node = table.parent
    while node is not None:
        with_ = node.args.get("with_")
        if with_ is not None and child is not with_:
            if any(cte.alias == table.name for cte in with_.expressions):
                return True
        if isinstance(node, exp.With):
            # Inside a CTE: only earlier ones are visible, or itself if recursive.
            position = next(i for i, cte in enumerate(node.expressions) if cte is child)
            visible = node.expressions[: position + (1 if node.args.get("recursive") else 0)]
            if any(cte.alias == table.name for cte in visible):
                return True
        child, node = node, node.parent
    return False
