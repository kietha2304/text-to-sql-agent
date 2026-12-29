# data

What the numbers mean. This dbt project holds two things:

- **`internal_mcp`**: views in ClickHouse, over the `gold` tables of `e2e-data-platform`. It is all the agent can read.
  Personal data is left out, and every column has a description. A view holds no data: that stays in the lakehouse.
- **`internal_metric`**: the definitions of the metrics. They are not tables. The gateway reads them and has
  MetricFlow write the SQL for each question.

```text
data/
├── models/internal_mcp/       one .sql and one .yml file per view
├── models/internal_metric/    one .yml file per domain in knowledge/
├── macros/                    how a view is created, and removed views dropped
├── tests/                     no personal data, and no gold column forgotten
└── profiles.yml               the connection to ClickHouse
```

dbt writes the views and the gateway reads them. Each has its own ClickHouse user:

```text
dbt ─────────────── internal_mcp_writer ──┐
                                          ▼
agent ──► gateway ── internal_mcp_reader ──► ClickHouse: internal_mcp ──► lakehouse: gold
```

| User | Used by | Can |
| --- | --- | --- |
| `internal_mcp_writer` | dbt | Add, replace and drop views in `internal_mcp`, and read `gold`, `marts` and `serving` |
| `internal_mcp_reader` | The gateway | Read `internal_mcp`, and nothing else |

A view reads `gold` with the rights of the writer, who made it. So the reader gets the rows of a view, and never the
table behind it. Neither user can change the lakehouse: ClickHouse itself has read-only access to it.

## Run it

1. In `e2e-data-platform`, run `make up-dashboard`. It starts ClickHouse and creates `internal_mcp` and both users.
2. Create `data/.env` with the writer's password. `make passwords` there shows it. Git ignores this file.

   ```bash
   CLICKHOUSE_PASSWORD=
   ```

3. After every change here, run this from the repository root. It takes about two minutes.

   ```bash
   scripts/sync_knowledge.sh
   ```

   Then restart the gateway, which reads the definitions when it starts.

dbt connects to ClickHouse at `127.0.0.1:8123` as `internal_mcp_writer`. Set `CLICKHOUSE_HOST`, `CLICKHOUSE_PORT` or
`CLICKHOUSE_USER` in `data/.env` if yours differ.

## Look at the views in a SQL client

Connect to ClickHouse at `localhost:8123` with the database `internal_mcp`, as `insights_internal`.

## Change a view

A view has exactly the columns in its `.yml` file. A column that is not listed cannot be reached by the agent.

- **Describe a column:** edit its `description`. It ends up in the view, in `describe_table` and in `knowledge/`.
- **Hide a column:** move it from `columns` to `hidden_columns`, with the reason.
- **Add a table:** add it to `_sources.yml`, copy a `.sql` file, and write the `.yml` file.
- **Hide a table:** delete its two files, and set `hidden` with the reason in `_sources.yml`. The next run drops the view.

`no_personal_data` fails if a view has a column named like personal data, such as `email`. It only looks at names, so
read a new table yourself. `every_gold_column_is_decided` warns about new `gold` columns that are neither offered nor
hidden.

## Change a metric

Each file in `internal_metric/` belongs to the domain of the same name in `knowledge/domains/`. It has two parts:

- **`semantic_models`** describe a view: its `entities` (the keys it can be joined on), `dimensions` (what to group and
  filter by) and `measures` (what to add up).
- **`metrics`** are built from measures, or from other metrics.

This is all a simple metric needs:

```yaml
  - name: gmv
    label: GMV
    description: "Value of the goods sold in US dollars. ..."
    type: simple
    type_params: {measure: goods_value_usd}
    filter: "{{ Dimension('order__is_confirmed') }} AND NOT {{ Dimension('order__is_cancelled') }}"
```

| Type | For | Example |
| --- | --- | --- |
| `simple` | One measure | `gmv` |
| `ratio` | One metric divided by another | `average_order_value` |
| `derived` | A formula, or a comparison with an earlier period | `take_rate`, `gmv_growth_month_over_month` |
| `cumulative` | Running totals | `gmv_month_to_date`, `gmv_last_7_days` |
| `conversion` | Who did a second thing within some days | `signup_to_purchase_rate_30_days` |

- Entities with the same name join by themselves. That is how sales can be split by `shop__shop_type` or
  `product__level1_category_name`.
- Write the description for someone choosing between metrics: what is counted, on which day, and what it leaves out.
- A new domain needs an `INDEX.md` with the two comment lines where its metrics go.

[dbt's guide](https://docs.getdbt.com/docs/build/build-metrics-intro) explains every option. This project uses the format
with `measures`.
