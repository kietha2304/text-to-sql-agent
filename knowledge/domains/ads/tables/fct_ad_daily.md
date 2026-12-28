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
