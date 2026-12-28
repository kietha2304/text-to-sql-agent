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
