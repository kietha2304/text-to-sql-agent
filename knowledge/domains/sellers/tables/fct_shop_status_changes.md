# fct_shop_status_changes

## Traps

- **Each shop opens with a row where `from_status` is null.** Counting rows is not counting changes. Verified is `from_status = 'pending_review' AND to_status = 'active'`.
- **It cannot tell how long holidays or suspensions last.** No return to active is recorded, and only shops that are on holiday now have a holiday row, so past holidays are missing. Do not read this as a rise in holidays.
- **Suspensions and closures start only when the order history does**, while openings go back further. No suspensions before that means not recorded, not none.
- **Not every closure is the platform's doing.** More than half are the seller's own request. Split by `reason` or `changed_by`.
- `shop_type` is the type now, not at the time of the change.

## Joins

`shop_id` to `dim_shops`, several rows per shop: reduce to one row per shop first, for example the earliest verification.
