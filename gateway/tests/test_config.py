import pytest

from gateway.catalog import Catalog
from gateway.config import Account, account_from_env
from gateway.errors import ConfigError
from gateway.tests.conftest import make_manifest, make_semantic_manifest


def set_env(monkeypatch, audience="", column="", account_id=""):
    monkeypatch.setenv("GATEWAY_AUDIENCE", audience)
    monkeypatch.setenv("GATEWAY_ACCOUNT_COLUMN", column)
    monkeypatch.setenv("GATEWAY_ACCOUNT_ID", account_id)


def test_audience(monkeypatch):
    set_env(monkeypatch, "internal")
    assert account_from_env() is None
    set_env(monkeypatch, "account", "shop_id", "42")
    assert account_from_env() == Account("shop_id", "42")


@pytest.mark.parametrize(
    "values",
    [
        (),  # Nothing chosen
        ("everyone",),
        ("account",),
        ("account", "shop_id"),
        ("account", "", "42"),
        ("internal", "", "42"),  # Filter asked for, but it would not be applied
    ],
)
def test_unclear_audience_is_refused(monkeypatch, values):
    set_env(monkeypatch, *values)
    with pytest.raises(ConfigError):
        account_from_env()


def test_table_patterns():
    def tables(*patterns):
        files = make_manifest(), make_semantic_manifest()
        return list(Catalog.from_manifest(*files, None, list(patterns)).tables)

    assert tables("gateway_test.fct_*") == ["fct_subscriptions", "fct_invoices"]
    assert tables("gateway_test.fct_subscriptions") == ["fct_subscriptions"]
    assert tables("*", "!gateway_test.fct_subscriptions") == ["fct_invoices", "dim_dates"]
    for wrong in ["!gold.*", "gold.*", "fct_subscriptions"]:
        with pytest.raises(ConfigError, match="matches no dbt model"):
            tables(wrong)


def test_metrics_need_all_their_tables():
    files = make_manifest(), make_semantic_manifest()
    catalog = Catalog.from_manifest(*files, None, ["gateway_test.fct_invoices"])
    assert list(catalog.metrics) == ["billed"]
    assert not Catalog.from_manifest(*files, None, ["gateway_test.dim_dates"]).metrics
