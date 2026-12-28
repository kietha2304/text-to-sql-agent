# fct_voucher_claims

One row per voucher a user saved. For totals per voucher, `dim_vouchers` already has them.

## Traps

- **`used` includes orders never paid for or cancelled later.** For uses that led to a sale, use `fct_voucher_uses` with its filters.
- **`days_to_use` is 0 for every used voucher**: in this data, a voucher that is used is claimed and used at the same moment. Do not report how long buyers wait.
- **Recent claims are not finished.** `claimed` means still open, and turns into `expired` only when the voucher ends, up to about two months later for shop vouchers. Work out expiry rates on vouchers that have ended.
- There is no order here. To get from a voucher to its orders, use `fct_voucher_uses`.

## Joins

`voucher_id` to `dim_vouchers`, `user_id` to `dim_buyers` with a left join: users who never ordered are not in it.
