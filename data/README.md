# data

What the numbers mean. This dbt project holds two things:

- **`internal_mcp`**: views over the `gold` tables of `e2e-data-platform`, in the same lakehouse. It is all the agent
  can read. Personal data is left out, and every column has a description. A view holds no data of its own.
- **`internal_metric`**: the definitions of the metrics. They are not tables. The gateway reads them and has
  MetricFlow write the SQL for each question.

```text
data/
├── models/internal_mcp/       one .sql and one .yml file per view
├── models/internal_metric/    one .yml file per domain in knowledge/
├── macros/                    how a view is created, and removed views dropped
├── tests/                     no personal data, and no gold column forgotten
└── profiles.yml               the connection to Kyuubi
```

dbt writes the views, and StarRocks only reads them. Each side has its own account:

```text
dbt ── internal_mcp_writer ──► Kyuubi (Spark) ──► lakehouse.internal_mcp
                                                         ▲
agent ──► gateway ── internal_mcp_reader ──► StarRocks ──┘
```

| Account | Where | Used by | Can |
| --- | --- | --- | --- |
| `internal_mcp_writer` | Polaris, the lakehouse's catalog | dbt | Add, replace and drop views in `internal_mcp` |
| `internal_mcp_reader` | StarRocks | The gateway | Read `internal_mcp`, and nothing else |

Do not build the views through StarRocks. That needs a StarRocks catalog with write access, and StarRocks 4.1.8 then lets
any of its users drop or rewrite the views.

## Run it

1. In `e2e-data-platform`, run `make up`. It creates `internal_mcp` and both accounts, and starts Kyuubi and StarRocks.
   To start only Kyuubi, run `docker compose --profile spark up -d --wait kyuubi` there. Only dbt needs it, not the agent.
2. After every change here, run this from the repository root. It takes one to two minutes.

   ```bash
   scripts/sync_knowledge.sh
   ```

   Then restart the gateway, which reads the definitions when it starts.

dbt connects to Kyuubi at `127.0.0.1:10000`. Set `KYUUBI_HOST` and `KYUUBI_PORT` if it is somewhere else. Kyuubi asks for
no password, and it holds the writer's credentials itself. So anyone who can reach Kyuubi can change the lakehouse: keep
it off the network.

## Look at the views in a SQL client

Connect to StarRocks at `localhost:9030` with the database `lakehouse.internal_mcp`, as `insights_internal`. The views are
listed next to `gold` and `marts`. If they are missing, refresh the connection.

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
