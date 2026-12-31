# gateway

The gateway is an MCP server that lets the agent query our data platform. It is the only way
the agent can reach data, and it can only read. It can also be limited to one account's rows.

- [How it works](#how-it-works)
- [Tools](#tools)
- [Safety](#safety)
- [Run it](#run-it)
- [Settings](#settings)
- [Test it](#test-it)
- [Extend it](#extend-it)
- [Current limits](#current-limits)

## How it works

MCP (Model Context Protocol) is a standard way to give an AI model tools. The server publishes
a list of tools with descriptions and inputs. The agent reads the list, picks a tool and calls
it. The server does the work and returns the result. The agent never sees a database password.

```text
agent ── MCP ──> server.py ──> tools/ ──> pipeline.py ──> engines/ ──> ClickHouse
                                              │
                                              ├─ 1. guard/    one SELECT, approved functions
                                              ├─ 2. scoping/  approved tables, and one account's rows if set
                                              ├─ 3. row limit
                                              └─ 4. run SQL rebuilt from the checked version
```

| Part | Job |
| --- | --- |
| `server.py` | Starts the server, and names and describes the tools for the model |
| `tools/` | What each tool does |
| `pipeline.py` | The one path to the database, so no tool can skip a check |
| `guard/` | Refuses anything that is not a plain `SELECT` |
| `scoping/` | Allows only approved tables, and limits them to one account if set |
| `catalog.py` | Reads the available tables from the dbt manifest |
| `metric_layer.py` | Reads the metrics, and has MetricFlow write their SQL |
| `engines/` | One connector per data platform |
| `config.py` | Reads the settings |

### Example

The agent sends this to `run_sql`:

```sql
SELECT status, count(*) AS n FROM fct_subscriptions GROUP BY status
```

With `GATEWAY_AUDIENCE=account` and the account `acme`, ClickHouse receives roughly this:

```sql
SELECT status, COUNT(*) AS n
FROM (
  SELECT * FROM analytics.fct_subscriptions WHERE account_id = 'acme'
) AS fct_subscriptions
GROUP BY status
LIMIT 1001
```

The account filter sits inside the table, so nothing in the agent's query can undo it. The
limit is one more than the maximum of 1,000 rows, which shows whether any were left out.

## Tools

| Tool | Inputs | Returns |
| --- | --- | --- |
| `list_metrics` | Optional `search` | Every metric with its description. With `search`, the 20 best matches, and what the first 5 can be grouped by |
| `query_metrics` | `metrics`, and optional `group_by`, `filters`, `order_by`, `limit` | Rows, using the dbt metric definitions |
| `describe_table` | `table` | Columns, types and descriptions |
| `run_sql` | `sql` | Rows from one `SELECT` |

The agent should try metrics first and use `run_sql` only when none fits. The agent in `agent/` does not get
`list_metrics` and `describe_table`, because its `knowledge/` files say the same. No tool accepts an
account, so the model cannot ask for another one.

Example input for `query_metrics`, giving revenue and take rate by market for November 2026:

```json
{
  "metrics": ["revenue", "take_rate"],
  "group_by": ["market"],
  "filters": [
    {"dimension": "metric_time__month", "operator": "=", "value": "2026-11-01"}
  ],
  "order_by": ["-revenue"]
}
```

Time dimensions can end in `__day`, `__week`, `__month`, `__quarter` or `__year`.

### Metrics

The metrics are defined in [`data/`](../data/README.md). [MetricFlow](https://github.com/dbt-labs/metricflow), the engine
behind dbt's metrics, turns a call into SQL. It never connects to the database: its SQL goes through the same checks as
`run_sql`.

- A metric can use several tables: `revenue` adds fees and ad spend. Each table is added up on its own and the totals are
  put together afterwards, so no row is counted twice.
- Metrics asked for together can only be grouped by what they all have, such as `metric_time` (the day each one counts
  on) and `market`.
- Growth and running totals need `metric_time` in `group_by`.

The tables and metrics come from the files dbt writes to `data/target/`. `GATEWAY_TABLES` chooses which tables are
available, and a metric is only offered if all its tables are. If the setting is empty, the tables are the ones under the
`analytics_agent` exposure in dbt.

### SQL that means what it says

ClickHouse reads some standard SQL differently, mostly without an error. So the gateway changes a few things before it
runs a query, whoever wrote it. The code is in `engines/clickhouse.py`.

| In the query | ClickHouse on its own | Through the gateway |
| --- | --- | --- |
| `1.00 / 3`, with amounts | `0.33`: it keeps the decimals of the first number | `0.3333…` |
| Dividing by zero | An error | `NULL` |
| `LEFT JOIN` without a match | `0` or an empty text | `NULL` |
| `CAST(NULL AS Float64)` | An error | `NULL` |
| `date_trunc('month', day) AS day ... WHERE day > ...` | Filters on the month | Filters on the column `day` |
| `ORDER BY` or `LIMIT` after a `UNION` | Only for the last part | For the whole result |
| `SELECT o.shop_id` in a join | Can be called `o.shop_id` | `shop_id` |

SQL copied from `knowledge/` into another client can therefore give other numbers there, mostly rates.

## Safety

### Only SELECT can run

Two separate layers stop writes:

1. **SQL guard:** the query is parsed into a syntax tree, and anything other than one plain
   `SELECT` is refused.
2. **Database user:** it has `SELECT` only, and ClickHouse's `readonly = 1`. The gateway checks both at startup and
   will not start if the user can write or change settings.

Keep both. A read-only user can still make ClickHouse wait with `sleep()`, look at its settings and see the server's
name, so only the guard stops that.

| Refused | Example |
| --- | --- |
| Writes | `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `TRUNCATE` |
| Schema changes | `CREATE`, `ALTER`, `DROP` |
| Hidden writes | `SELECT 1; DROP TABLE t`, or a write after `WITH` |
| Commands and settings | `SET`, `GRANT`, `CALL`, `SHOW`, and `SETTINGS` after a query |
| Other data | `file()`, `url()`, `system`, other databases, unlisted tables |
| Unknown functions | `sleep()`, or any function the parser does not recognize. Also `arrayMap()` and `APPLY`, which run a function by its name |
| Letters outside a-z without quotes | `‘text’`: ClickHouse reads these as quotes, and the parser does not |

### Who sees which rows

`GATEWAY_AUDIENCE` has no default, so the account filter is only off when someone chose that.

- **`internal`:** for your own team. There is no account filter. Do not use it for customers.
- **`account`:** for one customer. Every table is filtered by `GATEWAY_ACCOUNT_COLUMN`, and the
  gateway will not start if a table lacks that column in its dbt YAML. For a reference table with
  no account data, set `meta: {shared: true}` in the model's config.

The agent's database user can only read `internal_mcp`. Its views leave out personal data such as names, emails and phone
numbers, so the agent cannot reach them, whatever it asks. [`data/`](../data/README.md#change-a-view) says how to hide more.

### Limits

Queries stop after 30 seconds and return at most 1,000 rows. Both can be changed in the settings.

## Run it

You need [uv](https://docs.astral.sh/uv/) and a ClickHouse that has the dbt models. Run the commands from the repository root.

1. Create a read-only ClickHouse user. The `e2e-data-platform` setup creates one called `internal_mcp_reader`,
   which reads `internal_mcp`. Run `make passwords` there to see its password. For another ClickHouse, use
   `infra/policies/clickhouse_readonly.sql`.
2. Build the views: see [`data/`](../data/README.md#run-it). This also writes the files that list the tables and metrics.
   After any change there, restart the gateway.

3. Create `gateway/.env` with the settings below. Git ignores this file. [Settings](#settings) explains
   each one.

   ```bash
   GATEWAY_ENGINE=clickhouse
   GATEWAY_AUDIENCE=internal
   GATEWAY_TABLES=internal_mcp.*
   CLICKHOUSE_HOST=127.0.0.1
   CLICKHOUSE_PORT=8123
   CLICKHOUSE_USER=internal_mcp_reader
   CLICKHOUSE_PASSWORD=
   ```

4. Connect a client. The server talks over stdin and stdout, so the client starts it for you.

   To try the tools in a browser (needs Node.js):

   ```bash
   npx @modelcontextprotocol/inspector uv run --project gateway --env-file gateway/.env python -m gateway.server
   ```

   To add it to Claude Code:

   ```bash
   claude mcp add analytics -- uv run --project gateway --env-file gateway/.env python -m gateway.server
   ```

### If it does not start

| Message | Fix |
| --- | --- |
| `Set CLICKHOUSE_HOST` (or another name) | Fill in that setting in `gateway/.env` |
| `dbt manifest not found` | Repeat step 2, and check `GATEWAY_MANIFEST` |
| `matches no dbt model` | Fix the name in `GATEWAY_TABLES`, or repeat step 2 if the model is new |
| `The ClickHouse user is not read-only`, or `has the wrong settings` | Use the user from step 1 |
| `has no documented ... column` | Add the column to the model's YAML, mark the table as shared, or leave it out |
| `Cannot check the ClickHouse user's privileges` | Check that ClickHouse is running, and check the host, port and password |

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `GATEWAY_ENGINE` | `clickhouse` | The data platform. Only `clickhouse` for now. |
| `GATEWAY_AUDIENCE` | Required | `internal` (every row) or `account` (one account's rows) |
| `GATEWAY_ACCOUNT_COLUMN` | Required for `account` | Column to filter by, such as `shop_id` |
| `GATEWAY_ACCOUNT_ID` | Required for `account` | The account whose rows are returned |
| `GATEWAY_TABLES` | The dbt exposure | Tables the agent may use, such as `internal_mcp.*,!internal_mcp.dim_users` |
| `GATEWAY_MANIFEST` | `data/target/manifest.json` | Path to the dbt manifest. `semantic_manifest.json`, with the metrics, must be next to it. |
| `GATEWAY_MAX_ROWS` | `1000` | Most rows a query can return |
| `GATEWAY_TIMEOUT_SECONDS` | `30` | Query time limit |
| `CLICKHOUSE_HOST` | Required | |
| `CLICKHOUSE_PORT` | `8123` | The HTTP port |
| `CLICKHOUSE_USER` | Required | Must be read-only |
| `CLICKHOUSE_PASSWORD` | Empty | |
| `CLICKHOUSE_SSL_CA` | Empty | Path to a CA certificate, which turns on TLS |

## Test it

The tests log in as an administrator without a password and try to do damage, so give them a throwaway
ClickHouse. **Never use the port of a server you care about.**

```bash
docker run -d --name gateway-test -p 127.0.0.1:18123:8123 -e CLICKHOUSE_SKIP_USER_SETUP=1 \
  -e CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1 clickhouse/clickhouse-server:26.12.11.7
# Wait about 5 seconds for it to start
CLICKHOUSE_TEST_PORT=18123 uv run --project gateway python -m pytest gateway/tests
docker rm -f gateway-test
```

Without `CLICKHOUSE_TEST_PORT`, the tests that need a server are skipped. CI runs all of them on
every pull request that changes `gateway/` or `infra/`.

`tests/test_select_only.py` attacks the guard with thousands of disguised and randomly mixed
statements. Whatever the guard accepts is run as the administrator. The test fails if any data, table, user,
grant or setting changed, or if a query shows the rows of another account.

## Extend it

**Allow a function:** add its name to `ALLOWED_FUNCTIONS` in `guard/sql_guard.py`. Make sure it
cannot write, wait, read files or use the network.

**Add a tool:** write it in `tools/`, then register it in `server.py`. If it reads data, it must
call `gateway.run()`, never the engine directly.

**Add a data platform:**

1. Add a class in `engines/` with the methods in `engines/base.py`. Its `verify_read_only` must
   refuse any user who can write.
2. Add it to `create_engine` in `engines/__init__.py`.
3. Run the tests on it too, especially `tests/test_select_only.py`. Each platform has its own ways to
   write, so add them to `WRITES`. [sqlglot](https://github.com/tobymao/sqlglot)
   must support the dialect.

**Upgrade MetricFlow:** the gateway uses its internal classes, so its version is pinned. Run the tests, including
ClickHouse, before changing it.

**Upgrade sqlglot:** the guard depends on how it parses SQL, so its version is pinned. Run the
tests, including ClickHouse, before changing it.

## Current limits

- **One audience per server.** The audience and account come from settings. For customers, the account
  must come from the login token before several of them share a gateway.
- **Local only.** Remote clients need HTTP with login, which is not built yet.
- **`coins_outstanding` is slow:** about 12 seconds. ClickHouse compares every coin movement with every day before it adds
  them up. All other metrics take about a second or less.
- **Not in MetricFlow for ClickHouse:** percentiles that must return an existing value (`use_discrete_percentile`).
- **A few questions at a time.** The local ClickHouse has two processor cores. More questions at once all get their
  answers, but wait for each other.
