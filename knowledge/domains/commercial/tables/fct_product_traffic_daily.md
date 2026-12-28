# fct_product_traffic_daily

One row per product and day with traffic: impressions, views, visitors, add to carts and likes.

## Traps

- `fct_product_daily` has the same traffic next to sales and ads. Use this table only for `likes`, or for levels of category.
- `unique_visitors` cannot be added up over days or products.
- Traffic starts about a week before orders do. Start at the oldest order date when comparing them.
- It is large. Always filter on `traffic_date`.
