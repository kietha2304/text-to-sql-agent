# fct_ad_daily

The first choice for ad results. `sum(spend_usd)` by `stat_date` is the platform's advertising revenue.

## Traps

- **`orders` and `sales_amount` include orders never paid for or cancelled later**, so the return on ad spend is about 9% too high. That is the usual ad-report figure: use it, but say so.
- **Do not divide `sales_amount_usd` by GMV.** GMV leaves out cancelled orders and counts on the day of the order, not of the click. For the share of sales from ads, use `is_ad_attributed` on `fct_order_items` for both parts.
- **`orders` cannot be added up to a number of orders.** An order with products from two ads counts for both, about 8% too many over a month. For different orders, use `count(DISTINCT order_id)` on `fct_order_items` with `is_ad_attributed`.
- **The last 7 days are not finished**: a click can still lead to an order, so their return looks low. Spend is final once the day ends.
- **Work out rates from their parts.** Return on ad spend is `sum(sales_amount_usd) / sum(spend_usd)`, click-through rate `sum(clicks) / sum(impressions)`, conversion rate `sum(orders) / sum(clicks)`, cost per click `sum(spend_usd) / sum(clicks)`.
- **Advertisers over a period** are `count(DISTINCT shop_id)` over the whole period. Daily counts cannot be added up.
- A shop's return rests on few orders: in 90 days, about a quarter of advertisers have fewer than five. Set a minimum spend before ranking.

## Joins

`ad_campaign_id` to `dim_ad_campaigns`, `shop_id` to `dim_shops`, `product_id` to `dim_products`. To compare with sales, group both sides by shop or product and period first.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per ad, day and placement: what the ad did, as the ad system reports it. One ad is one product in one campaign. The current day's rows keep changing until the day ends. Orders and sales are those credited to a click: placed within 7 days of it and counted on the day of the click, not of the order. stat_date is a day in the market's time zone. The key is ad_id, stat_date and placement.

| Column | Description |
| --- | --- |
| `ad_id` | bigint. Ad the figures are for. |
| `stat_date` | date. Day the figures are for. |
| `placement` | varchar. Where the ad was shown: search, daily_discover, similar_products or shop_page. |
| `ad_campaign_id` | bigint. Campaign the ad belongs to. |
| `product_id` | bigint. Product the ad promotes. |
| `shop_id` | bigint. Shop that runs and pays for the campaign. |
| `market_code` | varchar. Market that shop sells in. |
| `currency_code` | varchar. Currency of spend and sales_amount. |
| `campaign_type` | varchar. Kind of campaign: search, discovery or shop. |
| `impressions` | int. Times the ad was shown. |
| `clicks` | int. Times it was clicked. |
| `spend` | decimal(14, 2). What those clicks cost the seller, in the market's currency. Ad spend is the platform's advertising revenue. |
| `orders` | int. Orders placed within 7 days of a click on the ad, counted on the day of the click. |
| `items_sold` | int. Units in those orders. |
| `sales_amount` | decimal(16, 2). Value of those orders' lines for the advertised product, in the market's currency. |
| `spend_usd` | decimal(24, 2). spend in US dollars, at the exchange rate of stat_date. |
| `sales_amount_usd` | decimal(26, 2). sales_amount in US dollars, at the exchange rate of stat_date. |
<!-- End of columns -->
