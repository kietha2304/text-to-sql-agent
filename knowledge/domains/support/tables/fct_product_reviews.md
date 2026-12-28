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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per rating a buyer gave a product after their order completed, one per order line. Reviews the platform has hidden are included: keep is_published for what buyers see. review_date is in the time zone of the shop's market.

| Column | Description |
| --- | --- |
| `review_id` | bigint. Primary key. |
| `order_item_id` | bigint. Order line reviewed. A line is reviewed once. |
| `product_id` | bigint. Product reviewed. |
| `shop_id` | bigint. Shop that sold it. |
| `user_id` | bigint. Buyer who wrote the review. |
| `market_code` | varchar. Market the shop sells in. |
| `rating` | int. Stars, 1 to 5. |
| `has_comment` | boolean. True when the buyer wrote text with the rating. |
| `has_media` | boolean. True when the buyer attached photos or a video. |
| `review_status` | varchar. published, or hidden by the platform for breaking the rules. |
| `is_published` | boolean. True when the review is published. |
| `has_seller_reply` | boolean. True when the seller has replied to the review. |
| `hours_to_reply` | double. Hours from the review to the seller's reply, to one decimal. Null when the seller has not replied. |
| `review_date` | date. Calendar day the review was posted. |
| `reviewed_at` | datetime. When the review was posted. |
<!-- End of columns -->
