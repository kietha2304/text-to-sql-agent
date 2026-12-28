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
agent ── MCP ──> server.py ──> tools/ ──> pipeline.py ──> engines/ ──> StarRocks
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
| `metricflow_starrocks.py` | Teaches MetricFlow to write StarRocks SQL |
| `engines/` | One connector per data platform |
| `config.py` | Reads the settings |

### Example

The agent sends this to `run_sql`:

```sql
SELECT status, count(*) AS n FROM fct_subscriptions GROUP BY status
```

With `GATEWAY_AUDIENCE=account` and the account `acme`, StarRocks receives roughly this:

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

The agent should try metrics first and use `run_sql` only when none fits. No tool accepts an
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

MetricFlow does not support StarRocks. `metricflow_starrocks.py` adds it from the outside, without changing MetricFlow.

The tables and metrics come from the files dbt writes to `data/target/`. `GATEWAY_TABLES` chooses which tables are
available, and a metric is only offered if all its tables are. If the setting is empty, the tables are the ones under the
`analytics_agent` exposure in dbt.

## Safety

### Only SELECT can run

Two separate layers stop writes:

1. **SQL guard:** the query is parsed into a syntax tree, and anything other than one plain
   `SELECT` is refused.
2. **Database user:** it has `SELECT` only. The gateway checks its privileges at startup and will
   not start if it can write.

Keep both. StarRocks lets a `SELECT`-only user create temporary tables, write query results to files,
and read files on the server. No grant prevents that, so only the guard stops it.

| Refused | Example |
| --- | --- |
| Writes | `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `TRUNCATE` |
| Schema changes | `CREATE`, `ALTER`, `DROP` |
| Hidden writes | `SELECT 1; DROP TABLE t`, or a write after `WITH` |
| Commands and settings | `SET`, `GRANT`, `CALL`, `SHOW`, and hints that change the timeout |
| Other data | `FILES()`, `information_schema`, other databases, unlisted tables |
| Unknown functions | `sleep()`, or any function the parser does not recognize |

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

You need [uv](https://docs.astral.sh/uv/) and a StarRocks that can read the dbt models. Run the commands from the repository root.

1. Create a read-only StarRocks user. The `e2e-data-platform` setup creates one called `internal_mcp_reader`,
   which reads `internal_mcp`. Run `make passwords` there to see its password. For another StarRocks, use
   `infra/policies/starrocks_readonly.sql`.
2. Build the views: see [`data/`](../data/README.md#run-it). This also writes the files that list the tables and metrics.
   After any change there, restart the gateway.

3. Create `gateway/.env` with the settings below. Git ignores this file. [Settings](#settings) explains
   each one.

   ```bash
   GATEWAY_ENGINE=starrocks
   GATEWAY_AUDIENCE=internal
   GATEWAY_TABLES=internal_mcp.*
   STARROCKS_HOST=127.0.0.1
   STARROCKS_PORT=9030
   STARROCKS_CATALOG=lakehouse
   STARROCKS_USER=internal_mcp_reader
   STARROCKS_PASSWORD=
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
| `Set STARROCKS_HOST` (or another name) | Fill in that setting in `gateway/.env` |
| `dbt manifest not found` | Repeat step 2, and check `GATEWAY_MANIFEST` |
| `matches no dbt model` | Fix the name in `GATEWAY_TABLES`, or repeat step 2 if the model is new |
| `The StarRocks user is not read-only` | Use the user from step 1, not `root` |
| `has no documented ... column` | Add the column to the model's YAML, mark the table as shared, or leave it out |
| `Cannot check the StarRocks user's privileges` | Check that StarRocks is running, and check the host, port and password |

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `GATEWAY_ENGINE` | `starrocks` | The data platform. Only `starrocks` for now. |
| `GATEWAY_AUDIENCE` | Required | `internal` (every row) or `account` (one account's rows) |
| `GATEWAY_ACCOUNT_COLUMN` | Required for `account` | Column to filter by, such as `shop_id` |
| `GATEWAY_ACCOUNT_ID` | Required for `account` | The account whose rows are returned |
| `GATEWAY_TABLES` | The dbt exposure | Tables the agent may use, such as `internal_mcp.*,!internal_mcp.dim_users` |
| `GATEWAY_MANIFEST` | `data/target/manifest.json` | Path to the dbt manifest. `semantic_manifest.json`, with the metrics, must be next to it. |
| `GATEWAY_MAX_ROWS` | `1000` | Most rows a query can return |
| `GATEWAY_TIMEOUT_SECONDS` | `30` | Query time limit |
| `STARROCKS_HOST` | Required | |
| `STARROCKS_PORT` | `9030` | The MySQL protocol port |
| `STARROCKS_CATALOG` | Empty | External catalog, such as `lakehouse`. dbt says which database each table is in. |
| `STARROCKS_DATABASE` | Empty | One database that holds every table. Set this or the catalog, not both. |
| `STARROCKS_USER` | Required | Must be read-only |
| `STARROCKS_PASSWORD` | Empty | |
| `STARROCKS_SSL_CA` | Empty | Path to a CA certificate, which turns on TLS |

## Test it

The tests log in as `root` without a password and try to do damage, so give them a throwaway
StarRocks. **Never use the port of a server you care about.**

```bash
docker run -d --name gateway-test -p 127.0.0.1:19030:9030 starrocks/allin1-ubuntu:4.1.8
# Wait about 30 seconds for it to start
STARROCKS_TEST_PORT=19030 uv run --project gateway python -m pytest gateway/tests
docker rm -f gateway-test
```

Without `STARROCKS_TEST_PORT`, the tests that need a server are skipped. CI runs all of them on
every pull request that changes `gateway/` or `infra/`.

`tests/test_select_only.py` attacks the guard with thousands of disguised and randomly mixed
statements. Whatever the guard accepts is run as `root`, and the test fails if any data, table,
user, grant or setting changed.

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

**Upgrade MetricFlow:** the StarRocks part uses its internal classes, so its version is pinned. Run the tests,
including StarRocks, before changing it.

**Upgrade sqlglot:** the guard depends on how it parses SQL, so its version is pinned. Run the
tests, including StarRocks, before changing it.

## Current limits

- **One audience per server.** The audience and account come from settings. For customers, the account
  must come from the login token before several of them share a gateway.
- **Local only.** Remote clients need HTTP with login, which is not built yet.
- **Metrics that count different people over a rolling window are too heavy.** Active buyers over the last 30 days, for
  every day, ran out of memory on the local StarRocks. Counting them per month works.
- **Not in MetricFlow for StarRocks:** percentiles that must return an existing value (`use_discrete_percentile`), times
  finer than a second, and comparisons in a custom calendar.
- **A few questions at a time.** The local StarRocks has two processor cores. Eight streams of metric queries without a
  pause all got their answers, but a query then took about 1 second instead of 0.2. With less than 1.5 GB for its planner
  (`STARROCKS_FE_HEAP_MB` in `e2e-data-platform`), StarRocks can run out of memory and restart.
