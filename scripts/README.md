# scripts

- **`sync_knowledge.sh`**: run it after any change in `data/`. It builds and tests the views, rewrites the generated part
  of `knowledge/`, checks that nothing is missing, and runs every example and metric. It stops at the first step that fails.
  Kyuubi and StarRocks must be running.

The steps can also be run on their own:

| Script | Does | Needs |
| --- | --- | --- |
| `build_table_cards.py` | Writes `knowledge/generated/` and the metrics in each `INDEX.md` | The dbt manifest |
| `build_table_cards.py --check` | Checks that every table is in an `INDEX.md` and has notes, and that every link works | Nothing |
| `check_queries.py` | Runs every example and metric, and reports errors and empty results | StarRocks |

- **`create_chat_database.sh`**: run it once before the first start of the web chat. It creates the database and user
  `analytics_agent` in the metadata Postgres of e2e-data-platform, and writes the address to `agent/.env`. Running it
  again changes nothing.
