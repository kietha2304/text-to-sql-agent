# fct_order_items

One row per order line. Use it for sales by product, category, brand, campaign, ad or live session.

## Traps

- **It holds the lines of every order.** For sales, filter `is_confirmed AND NOT is_cancelled`.
- **Count orders with `count(DISTINCT order_id)`**, not `count(*)`.
- `line_amount` is after the seller's price discount, but before vouchers and coins. Those are on the order and are not split over the lines.
- `is_ad_attributed` and `order_source = 'ads'` are different: the first is about the line, the second about the whole order. They do not give the same sales.
- Categories are the product's current ones, not those at the time of the order.
- **Do not use the sales filter for return rates.** A fully returned order ends as cancelled, so the rate comes out at a fraction of the real one. See the logistics example on return rate by category.
- `returned_quantity` counts refunded units only. Open and rejected requests are in `fct_returns`.

## Joins

`order_id` to `fct_orders`, `product_id` to `dim_products`, `variant_id` to `dim_variants`, `category_id` to `dim_categories`. The order's date, market, buyer and status are already here.
