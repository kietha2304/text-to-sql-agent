# analytics-agent

An agent that answers analytics questions over governed data, with text, charts and tables. To start the web
chat, see [agent/README.md](agent/README.md#run-it).

## Project structure

```text
analytics-agent/
├── README.md
├── .gitignore                       # blocks CSV/Parquet under data/
├── compose.yml                      # everything that runs in Docker: the web chat and Langfuse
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
│   ├── GLOSSARY.md
│   ├── CONVENTIONS.md               # default filters, money, dates
│   └── domains/                     # commercial, finance, growth, marketing, ads,
│       └── commercial/              #   logistics, sellers, support
│           ├── INDEX.md             # where to look: metrics, examples, tables
│           ├── metrics/*.sql        # the SQL behind each metric, written from data/
│           ├── tables/*.md          # traps and business meaning, with the columns from data/
│           └── examples/*.sql       # verified queries
│
├── gateway/                         # MCP server, the only way to reach data
│   ├── server.py                    # starts the MCP server and registers the tools
│   ├── metric_layer.py              # MetricFlow writes the SQL of a metric
│   ├── engines/                     # one connector per data platform (ClickHouse today)
│   ├── tools/                       # list_metrics, query_metrics, describe_table, run_sql
│   ├── guard/                       # AST checks on generated SQL
│   ├── scoping/                     # account from auth, scoped credentials, workspace
│   └── tests/
│
├── agent/                           # model calls and conversation, no data credentials
│   ├── loop/                        # runs the workflow, loads knowledge/, makes charts and tables
│   ├── review/                      # review pass for high-stakes answers
│   ├── integrations/                # where people reach the agent
│   │   └── web/                     # chat page, its API and the chat history
│   └── tests/
│
├── evals/
│   ├── domains/                     # questions, answers, paraphrases: one file per domain
│   ├── routing/                     # picks the right domain
│   ├── isolation/                   # account A never sees account B
│   └── runner/run.py                # asks the agent, scores the replies, keeps the run in Langfuse
│
├── infra/
│   ├── policies/                    # storage and database access rules
│   ├── sandbox/                     # per-session query engine image
│   └── deploy/
│       └── langfuse/compose.yml     # Langfuse: shows how each question was answered
│
├── scripts/
│   ├── sync_knowledge.sh            # run after any change in data/
│   ├── build_table_cards.py         # data/ → metrics and columns in knowledge/
│   ├── check_queries.py             # runs every example and metric
│   ├── create_chat_database.sh      # run once: the database for the chat history
│   └── create_langfuse_stores.sh    # run once: where Langfuse keeps the traces
│
└── .github/
    ├── CODEOWNERS
    └── workflows/
        ├── data-ci.yml              # knowledge/ matches data/
        ├── knowledge-check.yml      # every table has notes, every link works
        ├── evals.yml                # run affected evals
        └── isolation.yml            # runs on every gateway/ or infra/ change
```
