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
