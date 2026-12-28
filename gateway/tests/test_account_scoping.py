"""Account `acme` must never see the row belonging to account `other`."""

import dataclasses

import pytest

from gateway.catalog import Catalog
from gateway.config import Account
from gateway.errors import ConfigError, GatewayError
from gateway.tests.conftest import ACME, make_manifest, make_semantic_manifest


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM fct_subscriptions",
        "SELECT * FROM fct_subscriptions WHERE account_id = 'other' OR 1 = 1",
        "SELECT * FROM fct_subscriptions AS x",
        "SELECT * FROM fct_subscriptions UNION ALL SELECT * FROM fct_subscriptions",
        "WITH a AS (SELECT * FROM fct_subscriptions) SELECT * FROM a",
        "WITH fct_subscriptions AS (SELECT * FROM fct_subscriptions) SELECT * FROM fct_subscriptions",
        "SELECT * FROM (SELECT * FROM fct_subscriptions) AS x",
        "SELECT * FROM fct_subscriptions WHERE customer_id IN (SELECT customer_id FROM fct_subscriptions)",
        "SELECT b.* FROM fct_subscriptions a LEFT JOIN fct_subscriptions b ON a.account_id <> b.account_id OR 1 = 1",
        "SELECT (SELECT max(mrr_amount) FROM fct_subscriptions) AS m",
        "SELECT b.* FROM (fct_subscriptions a JOIN fct_subscriptions b ON 1 = 1)",
    ],
)
def test_other_account_is_never_returned(gateway, sql):
    result = gateway.run(sql)
    assert result.rows
    values = {str(value) for row in result.rows for value in row}
    assert not values & {"other", "c9", "s5", "999.00"}


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM secrets",
        "SELECT (SELECT max(value) FROM secrets)",
        # A CTE in one subquery must not make the real table reachable elsewhere.
        "SELECT * FROM (WITH secrets AS (SELECT 1 AS value) SELECT * FROM secrets) x, secrets",
        "WITH secrets AS (SELECT * FROM secrets) SELECT * FROM secrets",
        "WITH a AS (SELECT * FROM secrets), secrets AS (SELECT 1 AS value) SELECT * FROM a",
    ],
)
def test_unapproved_tables_are_refused(gateway, sql):
    with pytest.raises(GatewayError, match="not available"):
        gateway.run(sql)


def test_table_without_account_column_is_refused():
    manifest = make_manifest()
    model = next(iter(manifest["nodes"].values()))
    del model["columns"]["account_id"]
    with pytest.raises(ConfigError, match="account_id"):
        Catalog.from_manifest(manifest, make_semantic_manifest(), ACME, [])
    model["config"] = {"meta": {"shared": True}}
    catalog = Catalog.from_manifest(manifest, make_semantic_manifest(), ACME, [])
    assert not catalog.tables["fct_subscriptions"].has_account_data


@pytest.mark.parametrize("account_id", ["", "a' OR '1'='1", "a\\", "a b"])
def test_unsafe_account_ids_are_refused(account_id):
    with pytest.raises(ConfigError):
        Account("account_id", account_id)


def test_internal_users_see_every_account_but_only_approved_tables(gateway):
    internal = dataclasses.replace(gateway, account=None)
    assert internal.run("SELECT count(*) FROM fct_subscriptions").rows == [[5]]
    with pytest.raises(GatewayError, match="not available"):
        internal.run("SELECT * FROM secrets")
    with pytest.raises(GatewayError, match="Only SELECT"):
        internal.run("DELETE FROM fct_subscriptions")
