# fct_shop_status_changes

## Traps

- **Each shop opens with a row where `from_status` is null.** Counting rows is not counting changes. Verified is `from_status = 'pending_review' AND to_status = 'active'`.
- **It cannot tell how long holidays or suspensions last.** No return to active is recorded, and only shops that are on holiday now have a holiday row, so past holidays are missing. Do not read this as a rise in holidays.
- **Suspensions and closures start only when the order history does**, while openings go back further. No suspensions before that means not recorded, not none.
- **Not every closure is the platform's doing.** More than half are the seller's own request. Split by `reason` or `changed_by`.
- `shop_type` is the type now, not at the time of the change.

## Joins

`shop_id` to `dim_shops`, several rows per shop: reduce to one row per shop first, for example the earliest verification.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row for every change of a shop's status: verification, holidays, suspensions and closures. Rows are only ever added. change_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `status_change_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop whose status changed. |
| `market_code` | varchar. Market the shop sells in. |
| `shop_type` | varchar. Kind of shop now: standard, preferred or mall. |
| `from_status` | varchar. Status before. Null for the row written when the shop was opened. |
| `to_status` | varchar. Status after: pending_review, active, on_holiday, suspended or closed. |
| `reason` | varchar. Why, for example documents_verified, seller_request, too_many_penalty_points or counterfeit_goods. |
| `changed_by` | varchar. seller, platform_staff or system. |
| `change_date` | date. Calendar day the status changed. |
| `changed_at` | datetime. When the status changed. |
<!-- End of columns -->
