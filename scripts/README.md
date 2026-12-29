# scripts

- **`sync_knowledge.sh`**: run it after any change in `data/`. It builds and tests the views, rewrites the metrics and
  columns in `knowledge/`, checks that nothing is missing, and runs every example and metric. It stops at the first step that fails.
  ClickHouse must be running.

The steps can also be run on their own:

| Script | Does | Needs |
| --- | --- | --- |
| `build_table_cards.py` | Writes the metrics and columns in each domain of `knowledge/` | The dbt manifest |
| `build_table_cards.py --check` | Checks that every table and metric is in an `INDEX.md`, and that every link works | Nothing |
| `check_queries.py` | Runs every example and metric, and reports errors and empty results | ClickHouse |

- **`create_chat_database.sh`**: run it once before the first start of the web chat. It creates the database and user
  `analytics_agent` in the metadata Postgres of e2e-data-platform, and writes the address to `agent/.env`. Running it
  again changes nothing.
- **`create_langfuse_stores.sh`**: run it once before the first start of Langfuse. It creates a database in the
  metadata Postgres, a database in ClickHouse and a bucket in RustFS, all of e2e-data-platform, each with a user
  `langfuse` that can reach nothing else. It writes the passwords to `infra/deploy/langfuse/.env` and the agent's keys to
  `agent/.env`. Running it again keeps all of them, and the traces.
