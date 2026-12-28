# fct_listing_status_changes

## Traps

- **There is no approval rate.** Every recorded review ends in `active`. Rejections are not in the data, so "100% approved" is not a finding. What the platform acts on shows as bans of listings that were already on sale.
- **Bans and delistings start only when the order history does**, while listings go back further. Earlier months are not free of bans.
- **Listings approved before that date are mostly the opening stock**: they climb to over three times the later level, then drop at once. Do not report a fall in new listings.
- **`delisted` is not a punishment.** About half are the seller's request; the rest are out of stock or the shop closing.
- **Bans have three reasons**: `prohibited_item`, `wrong_category` and `counterfeit`, of similar size. Two of them do not add up to the total.

## Joins

`product_id` to `dim_products`, several rows per product. For the status now, use `product_status` there.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row for every change of a product listing's status: review, delisting and bans. Rows are only ever added. change_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `status_change_id` | bigint. Primary key. |
| `product_id` | bigint. Product whose status changed. |
| `shop_id` | bigint. Shop that lists the product. |
| `market_code` | varchar. Market that shop sells in. |
| `level1_category_id` | bigint. Top-level category of the product. |
| `from_status` | varchar. Status before. Null for the row written when the listing was created. |
| `to_status` | varchar. Status after: draft, pending_review, active, delisted or banned. |
| `reason` | varchar. Why, for example review_passed, seller_request, out_of_stock, prohibited_item, counterfeit or wrong_category. |
| `changed_by` | varchar. seller, platform_staff or system. |
| `change_date` | date. Calendar day the status changed. |
| `changed_at` | datetime. When the status changed. |
<!-- End of columns -->
