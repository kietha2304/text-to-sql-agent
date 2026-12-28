# fct_product_daily

One row per product and day with a sale, a view or an ad. The source for product rankings and the traffic funnel.

## Traps

- **Adding up `unique_visitors` does not give people.** A visitor counts once per product and day. There is no count of unique site visitors anywhere in the data.
- **Recompute rates from sums**: views / impressions, add to carts / views, orders / visitors. Traffic and orders are not linked by person.
- Sales already leave out cancelled and unpaid orders.
- **Days without activity have no row**, so an average over rows is an average over active days, not calendar days.
- Do not add up `orders` over products. For orders by category or market, count them in `fct_order_items` or `fct_orders`.
- Impressions and page views already include those from ads. Do not add `ad_impressions` to `impressions`.
- It is large. Always filter on `activity_date`.

## Joins

`product_id` to `dim_products` for the title and category. `shop_id` and `market_code` are already here.
