# fct_search_keywords_daily

One row per market, day and search term.

## Traps

- The newest and the oldest week are partial. Compare full weeks only.
- Terms are as typed, in local languages too, and are not grouped: spellings and plurals are separate rows.
- It shows searches, not sales. The data does not link a search to an order. The nearest is `order_source = 'search'` in `fct_orders`.
- Only the most searched terms of each day are kept. A term missing on a day was not necessarily unsearched, so its weekly or monthly total can be too low.
- Recompute `click_rate` over several days as `sum(result_clicks) / sum(searches)`.
