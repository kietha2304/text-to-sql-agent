# dim_ad_keywords

One row per keyword and ad, so the same term appears once for every ad that bids on it.

## Traps

- **Group by `keyword`, not `ad_keyword_id`**, for a report on search terms.
- **It has no results.** Clicks and spend come from `fct_ad_clicks` by `ad_keyword_id`.
- **`bid_amount` is the most a seller would pay, not what a click cost**, and is in the market's currency. The real cost per click is `cost` on `fct_ad_clicks`.
- **Most keywords have no search count.** `fct_search_keywords_daily` keeps only the most searched terms. Nearly nine in ten keywords with clicks are not among them, and they bring over a third of keyword clicks. A missing count means not tracked, not zero searches.
- A broad keyword also shows for similar searches, so its clicks do not all come from that exact term.

## Joins

`ad_keyword_id` to `fct_ad_clicks`. To `fct_search_keywords_daily`, group both sides by `market_code`, `keyword` and period first.
