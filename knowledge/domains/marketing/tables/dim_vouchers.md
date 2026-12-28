# dim_vouchers

One row per voucher, with running totals of claims and uses.

## Traps

- **`starts_at` and `ends_at` are in UTC.** Vouchers that open on the 1st start on the last day of the month before in UTC. For months, use `convert_tz(starts_at, 'UTC', timezone)` with `timezone` from `dim_markets`.
- **`used_count` includes orders never paid for or cancelled later**, about 8% of uses. For cost and sales, use `fct_voucher_uses`.
- **Never average `use_rate`.** Use `sum(used_count) / sum(claimed_count)`. Claim rate is `sum(claimed_count) / sum(total_quantity)`.
- **Months are uneven.** Shops issue nearly all their vouchers in one batch at the end of every second month, valid for about 60 days. The month a voucher starts is therefore often not the month it is used, and the cost by start month does not match the cost by order month.
- Vouchers that have not started yet are here too, with no claims. Leave them out of claim rates.
- `discount_value` is a percentage for percentage vouchers and money in the market's currency for the others. Never average it across types or markets.

## Joins

`voucher_id` to `fct_voucher_uses` and `fct_voucher_claims`, `shop_id` to `dim_shops` (null for platform vouchers).
