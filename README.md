# analytics-agent

An agent that answers analytics questions over governed data.

## Project structure

```text
analytics-agent/
├── README.md
├── .gitignore                       # blocks CSV/Parquet under data/
│
├── data/                            # what the numbers mean (dbt)
│   ├── README.md
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── internal_mcp/            # the views the agent reads, without personal data
│   │   │   ├── fct_orders.sql
│   │   │   └── fct_orders.yml       # column descriptions, tests, hidden columns
│   │   └── internal_metric/         # the metrics, one file per domain
│   │       └── commercial.yml
│   ├── macros/
│   └── tests/                       # no personal data, no column forgotten
│
├── knowledge/                       # what the agent reads
│   ├── AGENT.md                     # workflow + domain index, always loaded
│   ├── glossary.md
│   ├── conventions.md               # default filters, money, dates
│   ├── domains/                     # commercial, finance, growth, marketing, ads,
│   │   └── commercial/              #   logistics, sellers, support
│   │       ├── INDEX.md             # which table answers which question
│   │       ├── tables/*.md          # traps and business meaning
│   │       └── examples/*.sql       # verified queries
│   └── generated/                   # tables, metrics and their SQL from data/, never hand-edited
│
├── gateway/                         # MCP server, the only way to reach data
│   ├── server.py                    # starts the MCP server and registers the tools
│   ├── metric_layer.py              # MetricFlow writes the SQL of a metric
│   ├── metricflow_starrocks.py      # teaches MetricFlow StarRocks
│   ├── engines/                     # one connector per data platform (StarRocks today)
│   ├── tools/                       # list_metrics, query_metrics, describe_table, run_sql
│   ├── guard/                       # AST checks on generated SQL
│   ├── scoping/                     # account from auth, scoped credentials, workspace
│   └── tests/
│
├── agent/                           # model calls and conversation, no data credentials
│   ├── loop/                        # runs the workflow, loads knowledge/
│   ├── review/                      # review pass for high-stakes answers
│   ├── integrations/                # Slack, web
│   └── tests/
│
├── evals/
│   ├── domains/subscriptions.yaml   # questions, answers, paraphrases
│   ├── routing/                     # picks the right domain
│   ├── isolation/                   # account A never sees account B
│   └── runner/
│
├── infra/
│   ├── policies/                    # storage and database access rules
│   ├── sandbox/                     # per-session query engine image
│   └── deploy/
│
├── scripts/
│   ├── sync_knowledge.sh            # run after any change in data/
│   ├── build_table_cards.py         # data/ → knowledge/generated/
│   └── check_queries.py             # runs every example and metric
│
└── .github/
    ├── CODEOWNERS
    └── workflows/
        ├── data-ci.yml              # knowledge/ matches data/
        ├── knowledge-check.yml      # every table has notes, every link works
        ├── evals.yml                # run affected evals
        └── isolation.yml            # runs on every gateway/ or infra/ change
```
