# fct_voucher_claims

One row per voucher a user saved. For totals per voucher, `dim_vouchers` already has them.

## Traps

- **`used` includes orders never paid for or cancelled later.** For uses that led to a sale, use `fct_voucher_uses` with its filters.
- **`days_to_use` is 0 for every used voucher**: in this data, a voucher that is used is claimed and used at the same moment. Do not report how long buyers wait.
- **Recent claims are not finished.** `claimed` means still open, and turns into `expired` only when the voucher ends, up to about two months later for shop vouchers. Work out expiry rates on vouchers that have ended.
- There is no order here. To get from a voucher to its orders, use `fct_voucher_uses`.

## Joins

`voucher_id` to `dim_vouchers`, `user_id` to `dim_buyers` with a left join: users who never ordered are not in it.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per voucher saved to a user's wallet. It is then used on an order or left to expire. The market is the one the voucher is valid in, and claim_date is in its time zone.

| Column | Description |
| --- | --- |
| `voucher_claim_id` | bigint. Primary key. |
| `voucher_id` | bigint. Voucher claimed. |
| `user_id` | bigint. User who claimed it. |
| `market_code` | varchar. Market the voucher is valid in. |
| `issuer_type` | varchar. platform or shop: who issued the voucher and pays for the discount. |
| `shop_id` | bigint. Shop that issued the voucher. Null for a platform voucher. |
| `voucher_type` | varchar. fixed_amount off, percentage off, or free_shipping. |
| `claim_status` | varchar. claimed, used on an order, or expired unused. |
| `is_used` | boolean. True when the voucher was used on an order. |
| `is_expired` | boolean. True when the voucher expired unused. |
| `claim_date` | date. Calendar day the user claimed the voucher. |
| `claimed_at` | datetime. When the user claimed the voucher. |
| `used_at` | datetime. When it was used. Null until then. |
| `days_to_use` | double. Days from claim to use, to one decimal. Null for a voucher not used. |
<!-- End of columns -->
