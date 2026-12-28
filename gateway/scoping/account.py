"""Resolve every table to an approved one, and limit it to one account."""

from sqlglot import exp

from gateway.catalog import Catalog
from gateway.config import Account
from gateway.engines.base import Engine
from gateway.errors import GatewayError
from gateway.guard.sql_guard import physical_tables


def scope_tables(
    query: exp.Query, catalog: Catalog, engine: Engine, account: Account | None
) -> None:
    """Swap each table for a subquery that returns only the rows this user may see.

    `FROM fct_subscriptions` becomes
    `FROM (SELECT * FROM analytics.fct_subscriptions WHERE account_id = 'acme') AS fct_subscriptions`.
    The filter sits inside the table, so an OR in the user's query cannot undo it.
    Without an account (internal users) there is no filter, but only approved tables work.
    """
    for table in physical_tables(query):
        model = catalog.tables.get(table.name)
        if model is None:
            raise GatewayError(
                f"Table {table.name!r} is not available. "
                f"Available tables: {', '.join(sorted(catalog.tables))}."
            )
        rows = exp.select("*").from_(
            exp.Table(
                this=exp.to_identifier(model.physical_name, quoted=True),
                db=exp.to_identifier(engine.schema or model.schema, quoted=True),
                catalog=exp.to_identifier(engine.catalog, quoted=True) if engine.catalog else None,
            )
        )
        if account and model.has_account_data:
            column = exp.column(exp.to_identifier(account.column, quoted=True))
            rows = rows.where(column.eq(exp.Literal.string(account.id)))

        alias = table.args.get("alias") or exp.TableAlias(this=table.this.copy())
        table.replace(exp.Subquery(this=rows, alias=alias, joins=table.args.get("joins")))
