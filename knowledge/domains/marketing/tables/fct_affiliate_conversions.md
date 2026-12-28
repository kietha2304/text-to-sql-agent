# fct_affiliate_conversions

Sales through affiliates and what they cost. One row per order line, not per order.

## Traps

- **Leave out `rejected` for sales.** Those orders were cancelled, sent back in full or never paid for. With them, affiliate sales come out about 9% too high. Without them, sales match `fct_orders` with `order_source = 'affiliate'`.
- **`commission_amount` is filled in for every status.** Commission owed or paid is `conversion_status IN ('approved', 'paid')`. Already paid out is `paid` only.
- **Recent months look cheap**, because part of the commission is still `pending`. For a commission rate, take commission and sales of the same statuses: all but `rejected`.
- **Count orders with `count(DISTINCT order_id)`**: nearly half the orders have several lines.
- Rejection rate is rejected rows divided by all rows. It still rises for recent weeks.
- A line can also be credited to an ad click (`is_ad_attributed` on `fct_order_items`). Do not add affiliate and ad sales together.
- `affiliate_tier` is the tier now, so past months change when an affiliate moves up.

## Joins

`affiliate_id` to `dim_affiliates`, `order_item_id` to `fct_order_items` (one to one). `order_id` to `fct_orders` repeats the order for each line.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per order line bought after a click on an affiliate's link, with the commission the platform owes the affiliate for it. Conversions in every status are here: a rejected one, whose order was cancelled or returned, earns the affiliate nothing. order_date is the day the order was placed, in the market's time zone.

| Column | Description |
| --- | --- |
| `affiliate_conversion_id` | bigint. Primary key. |
| `affiliate_id` | bigint. Affiliate whose link led to the order. |
| `affiliate_tier` | varchar. The affiliate's tier now: standard, premium or key_opinion_leader. |
| `main_channel` | varchar. Where the affiliate mostly shares links: tiktok, facebook, instagram, youtube, blog or messaging. |
| `order_id` | bigint. Order that followed the click. |
| `order_item_id` | bigint. Order line the commission is on. |
| `shop_id` | bigint. The shop that sold the line. |
| `product_id` | bigint. Product sold. |
| `market_code` | varchar. Market the order was placed in. |
| `currency_code` | varchar. Currency of the amounts. |
| `order_date` | date. Calendar day the buyer placed the order. |
| `conversion_status` | varchar. pending until the order completes, then approved. rejected if the order is cancelled or returned, paid once paid out. |
| `line_amount` | decimal(25, 2). Value of the order line: unit price times quantity, in the market's currency. |
| `line_amount_usd` | decimal(35, 2). line_amount in US dollars, at the exchange rate of order_date. |
| `commission_rate` | decimal(6, 4). Commission as a fraction of the line's value (0.05 = 5%). |
| `commission_amount` | decimal(14, 2). Commission for the line, in the market's currency, whatever the status of the conversion. Owed only once the conversion is approved or paid. |
| `commission_amount_usd` | decimal(24, 2). commission_amount in US dollars, at the exchange rate of order_date. |
| `clicked_at` | datetime. When the buyer clicked the affiliate's link. |
| `created_at` | datetime. When the conversion was recorded, at checkout. |
<!-- End of columns -->
