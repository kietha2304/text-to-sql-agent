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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per voucher that buyers claim and then use at checkout. The platform pays for its own vouchers, and a shop pays for the vouchers it issues. The counts are running totals as of the last load.

| Column | Description |
| --- | --- |
| `voucher_id` | bigint. Primary key. |
| `market_code` | varchar. Market the voucher is valid in. |
| `issuer_type` | varchar. platform or shop: who issued the voucher and pays for the discount. |
| `shop_id` | bigint. Shop that issued the voucher, valid only on its orders. Null for a platform voucher. |
| `voucher_code` | varchar. Code of the voucher. Unique. |
| `voucher_type` | varchar. fixed_amount off, percentage off, or free_shipping. |
| `discount_value` | decimal(14, 2). Amount off in the market's currency for fixed_amount and free_shipping, or the percentage for percentage. |
| `max_discount_amount` | decimal(14, 2). Most a percentage voucher can take off, in the market's currency. Null for the other types. |
| `min_spend` | decimal(14, 2). Smallest order value the voucher can be used on, in the market's currency. |
| `total_quantity` | int. How many times the voucher can be claimed in all. |
| `claimed_count` | int. Times claimed so far. |
| `used_count` | int. Times used on an order so far. |
| `use_rate` | double. used_count divided by claimed_count, as a fraction (0.25 = 25%). Null while nobody has claimed the voucher. |
| `starts_at` | datetime. First moment the voucher can be used. |
| `ends_at` | datetime. Last moment the voucher can be used. |
| `is_expired` | boolean. True when ends_at had passed at the moment the table was built. |
<!-- End of columns -->
