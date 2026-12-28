# knowledge

What the agent reads to understand the business and its data. It covers the views in `internal_mcp`.

- `AGENT.md`: workflow and domain index, always loaded
- `glossary.md`: business terms
- `conventions.md`: default filters, money, dates and SQL rules
- `domains/`: one folder per business domain
  - `INDEX.md`: which metric or table answers which question
  - `tables/`: notes per table: traps, filters and joins
  - `examples/`: verified queries for common questions
- `generated/`: built from the dbt project in `data/`. Never edit these by hand.
  - `<table>.md`: a view's columns
  - `metrics.md`: what metrics can be grouped by
  - `metrics/<domain>.md`: what each metric counts
  - `metrics/<domain>/<metric>.sql`: the SQL behind it, by month

Every file can be reached from `AGENT.md` by following links.

What a column or a metric means belongs in [`data/`](../data/README.md). This folder explains when and how to use them.

## When something in data/ changes

```sh
scripts/sync_knowledge.sh
```

It builds the views, rewrites `generated/` and the list of metrics in each `INDEX.md`, names what is missing, and runs
every example and metric. See [`scripts/`](../scripts/README.md).

It cannot tell whether a note is still true. When a view's SQL changes, read its notes again.
