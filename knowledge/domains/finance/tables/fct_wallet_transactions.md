# fct_wallet_transactions

Every change of sellers' wallets. For what sellers earned, by day and type.

## Traps

- **Never add up `amount` over all types to get payouts.** It nets income against withdrawals. Filter `transaction_type`, and flip the sign for money going out.
- **`withdrawal` includes transfers that failed later.** The money comes back as an `adjustment`, often on a later day. For what really left, subtract adjustments or use completed rows in `fct_withdrawals`.
- **All adjustments so far are failed withdrawals**, but `withdrawal_id` is null on them, so they cannot be matched to one.
- **There are no `penalty` rows so far.** Shop penalties are given as points, in `fct_penalty_points`.
- **`ad_top_up` is not ad revenue.** Most ad credit is bought another way, so it is well under half of it. Use `spend_usd` in `fct_ad_daily`.
- `amount` has no US dollar column: join `dim_exchange_rates` on `currency_code` and `date_day = activity_date`.
- Shops paid in a month cannot be added up over months.

## Joins

`order_id` to `fct_settlements` (order income equals `escrow_amount`), `withdrawal_id` to `fct_withdrawals`, `shop_id` to `dim_shops`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

The ledger of sellers' wallets: one row per change. Income from settled orders, withdrawals to the bank, ad credit bought from the wallet, adjustments and penalties. Rows are only ever added, and a shop's rows add up to its wallet balance. activity_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `wallet_transaction_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop whose wallet changed. |
| `market_code` | varchar. Market the shop sells in. |
| `currency_code` | varchar. Currency of the amount. |
| `transaction_type` | varchar. order_income, withdrawal, ad_top_up, adjustment or penalty. |
| `amount` | decimal(16, 2). Money added (positive) or taken (negative), in the market's currency. |
| `order_id` | bigint. Order whose settlement this is. Null for other types. |
| `withdrawal_id` | bigint. Withdrawal this is. Null for other types. |
| `activity_date` | date. Calendar day the wallet changed. |
| `transacted_at` | datetime. When the wallet changed. |
<!-- End of columns -->
