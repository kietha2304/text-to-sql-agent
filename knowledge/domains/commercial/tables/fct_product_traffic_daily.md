# fct_product_traffic_daily

One row per product and day with traffic: impressions, views, visitors, add to carts and likes.

## Traps

- `fct_product_daily` has the same traffic next to sales and ads. Use this table only for `likes`, or for levels of category.
- `unique_visitors` cannot be added up over days or products.
- Traffic starts about a week before orders do. Start at the oldest order date when comparing them.
- It is large. Always filter on `traffic_date`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per product and day: how many buyers saw and looked at the product, as the tracking service reports it. The current day's row keeps changing until the day ends. traffic_date is a day in the market's time zone. The key is product_id with traffic_date.

| Column | Description |
| --- | --- |
| `product_id` | bigint. Product the figures are for. |
| `traffic_date` | date. Day the figures are for. |
| `shop_id` | bigint. Shop that lists the product. |
| `market_code` | varchar. Market that shop sells in. |
| `category_id` | bigint. Level 3 category the product is listed in. |
| `level1_category_id` | bigint. Top-level category of the product. |
| `impressions` | int. Times the product was shown in search results, category pages and recommendations. |
| `page_views` | int. Times the product page was opened. |
| `unique_visitors` | int. Different users who opened the product page that day. Added up over days or products, a user who came back or looked at several products counts more than once. |
| `add_to_carts` | int. Times the product was added to a cart. |
| `likes` | int. Times the product was liked. |
<!-- End of columns -->
