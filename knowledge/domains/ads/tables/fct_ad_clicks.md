# fct_ad_clicks

One row per paid click. Use it for keywords and for who clicked. For anything else `fct_ad_daily` is smaller and has the same clicks and spend.

## Traps

- **`cost` is in the market's currency and there is no US dollar column.** Join `dim_markets` for `currency_code`, then `dim_exchange_rates` on `currency_code` and `date_day = click_date`.
- **`ad_keyword_id` is null for more than a third of clicks**: only search campaigns have keywords. A keyword report covers search spend only.
- **It has no orders or sales.** Get them from `fct_order_items` by `ad_click_id`, with `is_confirmed AND NOT is_cancelled`. Orders come up to 7 days after the click, so read order dates 7 days past the period.
- Free clicks on search results are not here. They are in `fct_search_keywords_daily`.
- It has millions of rows: filter on `click_date`.

## Joins

`ad_keyword_id` to `dim_ad_keywords`, `ad_click_id` to `fct_order_items` (left join: most clicks sell nothing), `user_id` to `dim_buyers` with a left join: users who never ordered are not in it, and they make over a quarter of clicks.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per paid click on an ad, with the ad's campaign, product, shop and market. Rows are only ever added. click_date is in the time zone of the shop's market.

| Column | Description |
| --- | --- |
| `ad_click_id` | bigint. Primary key. |
| `ad_id` | bigint. Ad that was clicked: one product in one campaign. |
| `ad_keyword_id` | bigint. Keyword that showed the ad. Null for clicks that did not come from a search. |
| `ad_campaign_id` | bigint. Campaign the ad belongs to. |
| `product_id` | bigint. Product the ad promotes. |
| `shop_id` | bigint. Shop that runs and pays for the campaign. |
| `market_code` | varchar. Market that shop sells in. |
| `campaign_type` | varchar. Kind of campaign: search, discovery or shop. |
| `user_id` | bigint. User who clicked. |
| `placement` | varchar. Where the ad was shown: search, daily_discover, similar_products or shop_page. |
| `cost` | decimal(14, 2). What the click cost the seller, in the currency of the shop's market. |
| `click_date` | date. Calendar day the user clicked. |
| `clicked_at` | datetime. When the user clicked. |
<!-- End of columns -->
