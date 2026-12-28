# fct_withdrawals

Transfers to sellers' banks. For failure rates and speed; for all wallet flows use `fct_wallet_transactions`.

## Traps

- **Money that reached the bank is `withdrawal_status = 'completed'`.** About 1% fail and go back to the wallet, and those of the last few days are still processing.
- `hours_to_complete` is null for failed and processing transfers, so averages cover completed ones only. For recent days they lean towards the fast ones.
- `amount` is positive here and negative in `fct_wallet_transactions`.
- There is no US dollar column: join `dim_exchange_rates` on `currency_code` and `date_day = request_date`.
- Withdrawals are not what sellers earned in the period. That is `escrow_amount_usd` in `fct_settlements`.

## Joins

`shop_id` to `dim_shops`, `withdrawal_id` to `fct_wallet_transactions`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per transfer from a seller's wallet to their bank account, on request or on the weekly automatic payout. request_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `withdrawal_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop withdrawing. |
| `market_code` | varchar. Market the shop sells in. |
| `currency_code` | varchar. Currency of the amount. |
| `amount` | decimal(16, 2). Amount sent to the bank, in the market's currency. |
| `withdrawal_status` | varchar. processing, completed, or failed, in which case the money goes back to the wallet as an adjustment. |
| `request_date` | date. Calendar day the withdrawal was requested. |
| `requested_at` | datetime. When the withdrawal was requested. |
| `completed_at` | datetime. When the bank confirmed it. Null until then. |
| `hours_to_complete` | double. Hours from the request to the bank's confirmation, to one decimal. Null until confirmed. |
<!-- End of columns -->
