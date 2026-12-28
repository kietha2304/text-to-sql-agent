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
