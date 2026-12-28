# fct_penalty_points

## Traps

- **Standing counts one calendar quarter.** Sum `points` where `quarter` is that of the newest date. Tiers are 3 (watch), 6 (warned) and 12 (restricted). In the first weeks of a quarter nearly every shop looks good, so compare with the same point of the last quarter.
- **Points grow with orders.** Nearly half of the mall shops are over 12 points although they ship late least often. To compare shops, divide points by orders.
- **Standing is not status.** Restricted here is worked out from points, and `shop_status` can still be active. Nearly all suspended and closed shops have few points this quarter, so filter `shop_status = 'active'` before calling a shop good.
- **Count `points` or rows, and say which.** A late shipment costs 1 point, counterfeit 3.
- **It is not a count of late shipments.** Only about a third of them get a penalty. Use `is_late_shipment` on `fct_orders`.

## Joins

`shop_id` to `dim_shops`. `order_id` and `product_id` are null for most kinds of violation, so use left joins.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per penalty the marketplace gave a shop for breaking its rules. Points add up within a calendar quarter and bring restrictions at set totals. Rows are only ever added. issue_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `penalty_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop penalised. |
| `market_code` | varchar. Market the shop sells in. |
| `violation_type` | varchar. late_shipment, non_fulfilment (the seller cancelled or never shipped), prohibited_listing, counterfeit, spam_listing, abusive_chat or fake_orders. |
| `points` | int. Points given, 1 to 3 by how serious the violation is. |
| `order_id` | bigint. Order behind the penalty. Null for listing and chat violations. |
| `product_id` | bigint. Listing behind the penalty. Null for order and chat violations. |
| `quarter` | varchar. Calendar quarter the points count in, for example 2026-Q4. Totals start again each quarter. |
| `issue_date` | date. Calendar day the points were given. |
| `issued_at` | datetime. When the points were given. |
<!-- End of columns -->
