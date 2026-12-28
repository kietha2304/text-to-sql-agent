# fct_ad_credit_transactions

Money going into and out of sellers' prepaid ad credit.

## Traps

- **Top-ups are not revenue.** The platform earns the money when it is spent. For ad revenue use `spend_usd` in `fct_ad_daily`.
- **`daily_spend` is booked just after midnight, on the day after the spend.** The day after a big sale therefore looks like the peak. Use `fct_ad_daily` for spend by day. By month the two differ slightly.
- **Amounts have a sign.** `sum(amount)` is the change of the balance. Turn the sign around to show spend.
- `free_credit` is a gift from the platform, very small next to top-ups. Leave it out of money received.
- There are no refunds in the data so far.
- A shop's balance is `sum(amount)` over its whole history, and equals `ad_credit_balance` in `dim_shops`. Use the local currency for it: US dollar amounts are at the rate of each day.

## Joins

`shop_id` to `dim_shops`. Group by shop and period before joining to `fct_ad_daily`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

The ledger of shops' prepaid advertising credit: one row per change. Top-ups, free credit from the platform, each day's ad spend, and refunds. Rows are only ever added, and a shop's rows add up to its ad credit balance. transaction_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `ad_credit_transaction_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop whose credit changed. |
| `market_code` | varchar. Market the shop sells in. |
| `currency_code` | varchar. Currency of the amount. |
| `transaction_type` | varchar. top_up (the seller bought credit), free_credit (given by the platform), daily_spend (one row per shop and day with ad spend) or refund. |
| `amount` | decimal(14, 2). Credit added (positive) or used (negative), in the market's currency. |
| `amount_usd` | decimal(24, 2). amount in US dollars, at the exchange rate of transaction_date. |
| `transaction_date` | date. Calendar day the credit changed. |
| `transacted_at` | datetime. When the credit changed. |
<!-- End of columns -->
