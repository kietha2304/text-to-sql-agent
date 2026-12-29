"""Tests that need data run on a throwaway ClickHouse, whose port is in CLICKHOUSE_TEST_PORT.

They log in as its administrator without a password, and create and drop the database `gateway_test`.
"""

import json
import os

import clickhouse_connect
import pytest
from metricflow_semantic_interfaces.parsing.dir_to_model import (
    parse_yaml_files_to_semantic_manifest,
)
from metricflow_semantic_interfaces.parsing.objects import YamlConfigFile

from gateway.catalog import Catalog
from gateway.config import Account
from gateway.engines.clickhouse import ClickHouseEngine
from gateway.pipeline import Gateway

DATABASE = "gateway_test"
PASSWORD = "test"
COLUMNS = {
    "subscription_id": "Nullable(String)",
    "account_id": "Nullable(String)",
    "customer_id": "Nullable(String)",
    "status": "Nullable(String)",
    "started_on": "Nullable(Date)",
    "mrr_amount": "Nullable(Decimal(18, 2))",
}
ROWS = """
    ('s1', 'acme', 'c1', 'active', '2026-01-05', 10.50),
    ('s2', 'acme', 'c1', 'active', '2026-01-20', 20.00),
    ('s3', 'acme', 'c2', 'active', '2026-02-10', 30.00),
    ('s4', 'acme', 'c3', 'trialing', '2026-02-11', 0.00),
    ('s5', 'other', 'c9', 'active', '2026-01-01', 999.00)
"""
INVOICE_COLUMNS = {
    "invoice_id": "Nullable(String)",
    "account_id": "Nullable(String)",
    "customer_id": "Nullable(String)",
    "paid_on": "Nullable(Date)",
    "amount": "Nullable(Decimal(18, 2))",
}
# c1 has two invoices for two subscriptions: joining the tables would double both.
INVOICE_ROWS = """
    ('i1', 'acme', 'c1', '2026-01-10', 5.00),
    ('i2', 'acme', 'c1', '2026-01-25', 7.00),
    ('i3', 'acme', 'c4', '2026-03-01', 8.00),
    ('i4', 'other', 'c9', '2026-01-01', 500.00)
"""


METRICS = """
project_configuration:
  time_spines:
    - node_relation: {alias: dim_dates, schema_name: gateway_test}
      primary_column: {name: date_day, time_granularity: day}
---
semantic_model:
  name: subscriptions
  node_relation: {alias: fct_subscriptions, schema_name: gateway_test}
  defaults: {agg_time_dimension: started_on}
  entities:
    - {name: subscription, type: primary, expr: subscription_id}
    - {name: customer, type: foreign, expr: customer_id}
  dimensions:
    - {name: status, type: categorical}
    - {name: started_on, type: time, type_params: {time_granularity: day}}
  measures:
    - {name: customers, agg: count_distinct, expr: customer_id}
    - {name: total_mrr, agg: sum, expr: mrr_amount}
    - {name: median_mrr, agg: percentile, expr: mrr_amount, agg_params: {percentile: 0.5}}
---
semantic_model:
  name: invoices
  node_relation: {alias: fct_invoices, schema_name: gateway_test}
  primary_entity: invoice
  defaults: {agg_time_dimension: paid_on}
  entities:
    - {name: customer, type: foreign, expr: customer_id}
  dimensions:
    - {name: paid_on, type: time, type_params: {time_granularity: day}}
  measures:
    - {name: invoiced, agg: sum, expr: amount}
---
metric:
  name: active_customers
  description: Customers with an active subscription.
  type: simple
  type_params: {measure: customers}
  filter: "{{ Dimension('subscription__status') }} = 'active'"
---
metric:
  name: all_customers
  description: Customers with any subscription.
  type: simple
  type_params: {measure: customers}
---
metric:
  name: mrr
  description: Monthly revenue of active subscriptions.
  type: simple
  type_params: {measure: total_mrr}
  filter: "{{ Dimension('subscription__status') }} = 'active'"
---
metric:
  name: median_mrr
  description: The middle subscription.
  type: simple
  type_params: {measure: median_mrr}
---
metric:
  name: billed
  description: Invoices.
  type: simple
  type_params: {measure: {name: invoiced, fill_nulls_with: 0}}
---
metric:
  name: mrr_per_customer
  description: Average per customer.
  type: ratio
  type_params:
    numerator: {name: mrr}
    denominator: {name: all_customers, filter: "{{ Dimension('subscription__status') }} = 'active'"}
---
metric:
  name: total
  description: Both kinds of money.
  type: derived
  type_params:
    expr: mrr + invoices
    metrics: [{name: mrr}, {name: billed, alias: invoices}]
---
metric:
  name: mrr_growth
  description: Change from the month before.
  type: derived
  type_params:
    expr: mrr - before
    metrics: [{name: mrr}, {name: mrr, alias: before, offset_window: 1 month}]
---
metric:
  name: mrr_30_days
  description: Running total.
  type: cumulative
  type_params:
    measure: total_mrr
    cumulative_type_params: {window: 30 days}
"""

ACME = Account("account_id", "acme")


def make_model(schema, name, columns, description):
    return {
        "name": name,
        "schema": schema,
        "description": description,
        "config": {},
        "columns": {
            column: {"name": column, "data_type": kind, "description": ""}
            for column, kind in columns.items()
        },
    }


def make_manifest(schema=DATABASE):
    model = "model.analytics_agent.fct_subscriptions"
    invoices = "model.analytics_agent.fct_invoices"
    dates = "model.analytics_agent.dim_dates"
    nodes = {
        model: make_model(schema, "fct_subscriptions", COLUMNS, "One row per subscription."),
        invoices: make_model(schema, "fct_invoices", INVOICE_COLUMNS, "One row per invoice."),
        dates: make_model(schema, "dim_dates", {"date_day": "Nullable(Date)"}, "One row per day."),
    }
    nodes[dates]["config"] = {"meta": {"shared": True}}
    return {
        "exposures": {"e": {"name": "analytics_agent", "depends_on": {"nodes": list(nodes)}}},
        "nodes": nodes,
    }


def make_semantic_manifest(schema=DATABASE):
    """What dbt writes for MetricFlow, made from the same kind of YAML."""
    files = [YamlConfigFile(filepath="metrics.yml", contents=METRICS.replace(DATABASE, schema))]
    result = parse_yaml_files_to_semantic_manifest(files)
    assert not result.issues.has_blocking_issues, result.issues.to_pretty_json()
    return json.loads(result.semantic_manifest.json())


def server_port() -> int:
    if "CLICKHOUSE_TEST_PORT" not in os.environ:
        pytest.skip("CLICKHOUSE_TEST_PORT is not set")
    return int(os.environ["CLICKHOUSE_TEST_PORT"])


def connect_as_root(port: int):
    """Only a throwaway server has an administrator without a password."""
    return clickhouse_connect.get_client(
        host="127.0.0.1", port=port, autogenerate_session_id=False, settings={"mutations_sync": 1}
    )


def drop_sample(root, database: str) -> None:
    root.command(f"DROP USER IF EXISTS {database}_ro")
    root.command(f"DROP DATABASE IF EXISTS {database} SYNC")


def create_sample(root, database: str) -> None:
    """Create a database with a few rows, and a user who can only read it."""
    drop_sample(root, database)
    root.command(f"CREATE DATABASE {database}")

    def table(name, columns, rows):
        listed = ", ".join(f"{column} {kind}" for column, kind in columns.items())
        root.command(f"CREATE TABLE {database}.{name} ({listed}) ENGINE = MergeTree ORDER BY ()")
        root.command(f"INSERT INTO {database}.{name} {rows}")

    table("fct_subscriptions", COLUMNS, f"VALUES {ROWS}")
    table("fct_invoices", INVOICE_COLUMNS, f"VALUES {INVOICE_ROWS}")
    days = "SELECT toDate('2026-01-01') + number FROM numbers(121)"
    table("dim_dates", {"date_day": "Nullable(Date)"}, days)
    table("secrets", {"value": "String"}, "VALUES ('hidden')")
    create_reader(root, f"{database}_ro")
    root.command(f"GRANT SELECT ON {database}.* TO {database}_ro")


def create_reader(root, name: str, readonly: int = 1) -> None:
    """A user set up as in infra/policies/clickhouse_readonly.sql, without any privileges yet."""
    root.command(f"DROP USER IF EXISTS {name}")
    root.command(
        f"CREATE USER {name} IDENTIFIED BY '{PASSWORD}' SETTINGS readonly = {readonly}, "
        "join_use_nulls = 1, prefer_column_name_to_alias = 1, cast_keep_nullable = 1, "
        "max_execution_time = 30 CHANGEABLE_IN_READONLY"
    )


@pytest.fixture(scope="session")
def root():
    """The administrator of the throwaway server, with the sample data in place."""
    client = connect_as_root(server_port())
    create_sample(client, DATABASE)
    yield client
    drop_sample(client, DATABASE)
    client.close()


def make_engine(user=f"{DATABASE}_ro", password=PASSWORD, timeout_seconds=30):
    return ClickHouseEngine("127.0.0.1", server_port(), user, password, timeout_seconds)


@pytest.fixture
def gateway(root):
    catalog = Catalog.from_manifest(make_manifest(), make_semantic_manifest(), ACME, [])
    return Gateway(make_engine(), catalog, ACME, max_rows=100)
