# fct_product_reviews

Ratings of products, one per order line.

## Traps

- **Filter `is_published`** for what buyers see. Hidden reviews are 1% to 2% of rows. With the filter, counts match `rating_count` in `dim_shops`.
- **Average the reviews, not the averages** of products or shops: most have few reviews. Ask for a minimum number, such as 20, before ranking them.
- **`review_date` is not the order date.** Reviews come about 11 days after the order, sometimes several weeks. For the quality of orders placed in a month, join `fct_order_items` and group by its `order_date`. Recent orders then still miss many reviews.
- **Most order lines are never rated**, only about one in four. A rating says little about the buyers who stayed silent.
- A low rating means 1 or 2 stars. Categories and months differ by only a few hundredths of a star, so do not present that as a finding.

## Joins

`order_item_id` to `fct_order_items` (one to one), `product_id` to `dim_products` for the category, `shop_id` to `dim_shops`.
