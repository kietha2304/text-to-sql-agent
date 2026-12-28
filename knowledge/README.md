# knowledge

What the agent reads to understand the business and its data. It covers the views in `internal_mcp`.

- `AGENT.md`: workflow and domain index, always loaded
- `GLOSSARY.md`: business terms
- `CONVENTIONS.md`: default filters, money, dates and SQL rules
- `domains/`: one folder per business domain
  - `INDEX.md`: where to look, in this order: metrics, examples, tables, and what is not here
  - `metrics/`: the SQL behind each metric, by month
  - `tables/`: notes per table: traps, filters, joins and columns
  - `examples/`: verified queries for common questions

Every file can be reached from `AGENT.md` by following links.

A script writes these parts from the dbt project in `data/`, so never edit them by hand: `metrics/`, and what is between
the comments `Metrics` in `INDEX.md` and `Columns` in the table notes. The rest is written by hand.

What a column or a metric means belongs in [`data/`](../data/README.md). This folder explains when and how to use them.

## When something in data/ changes

```sh
scripts/sync_knowledge.sh
```

It builds the views, rewrites the metrics and columns in each domain, names what is missing, and runs
every example and metric. See [`scripts/`](../scripts/README.md).

It cannot tell whether a note is still true. When a view's SQL changes, read its notes again.
