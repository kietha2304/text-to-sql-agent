# fct_search_keywords_daily

One row per market, day and search term.

## Traps

- The newest and the oldest week are partial. Compare full weeks only.
- Terms are as typed, in local languages too, and are not grouped: spellings and plurals are separate rows.
- It shows searches, not sales. The data does not link a search to an order. The nearest is `order_source = 'search'` in `fct_orders`.
- Only the most searched terms of each day are kept. A term missing on a day was not necessarily unsearched, so its weekly or monthly total can be too low.
- Recompute `click_rate` over several days as `sum(result_clicks) / sum(searches)`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per market, day and search term: what buyers searched for, as the tracking service reports it. Only the most searched terms are kept. search_date is a day in the market's time zone. The key is market_code, search_date and keyword.

| Column | Description |
| --- | --- |
| `market_code` | varchar. Market the searches were made in. |
| `search_date` | date. Day the searches were made. |
| `keyword` | varchar. Search term, lower case. |
| `searches` | int. Times the term was searched. |
| `result_clicks` | int. Times a result of such a search was clicked. |
| `click_rate` | double. result_clicks divided by searches, as a fraction (0.25 = one click for every four searches). Null when searches is 0. |
<!-- End of columns -->
