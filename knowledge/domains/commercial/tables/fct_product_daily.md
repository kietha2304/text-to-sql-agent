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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per product and day on which it was sold, viewed or advertised. Sales count order lines on confirmed orders that are not cancelled, by the day the order was placed. Traffic and ad figures are as the tracking and ad systems report them, and the current day keeps changing until it ends. Amounts are in the market's currency unless the name ends in _usd. Days are in the market's time zone.

| Column | Description |
| --- | --- |
| `product_id` | bigint. Product the figures are for. |
| `activity_date` | date. Calendar day. |
| `shop_id` | bigint. Shop that lists the product. |
| `market_code` | varchar. Market that shop sells in. |
| `currency_code` | varchar. Currency of that market. |
| `level1_category_id` | bigint. Top-level category of the product. Null while the product is missing from dim_products. |
| `orders` | bigint. Different orders with the product. |
| `units_sold` | bigint. Units of the product sold. |
| `sales_amount` | decimal(35, 2). Value of the lines sold: unit price times quantity. |
| `sales_amount_usd` | decimal(38, 2). sales_amount in US dollars, at the exchange rate of the day. |
| `impressions` | int. Times the product was shown in search results, category pages and recommendations. |
| `page_views` | int. Times the product page was opened. |
| `unique_visitors` | int. Different users who opened the product page that day. |
| `add_to_carts` | int. Times the product was added to a cart. |
| `ad_impressions` | bigint. Times ads for the product were shown. |
| `ad_clicks` | bigint. Times they were clicked. |
| `ad_spend` | decimal(24, 2). What those clicks cost the shop. |
| `ad_spend_usd` | decimal(35, 2). ad_spend in US dollars, at the exchange rate of the day. |
<!-- End of columns -->
