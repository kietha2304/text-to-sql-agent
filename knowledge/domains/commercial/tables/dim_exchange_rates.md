# dim_exchange_rates

One row per currency and day.

## Traps

- **You rarely need it.** Most amounts already have a `_usd` column.
- Join on both `date_day` and `currency_code`. Missing one of them multiplies rows.
- Multiply by `usd_rate` to get US dollars. Do not divide.
- When `is_carried_forward` is true, the day's own rate was not loaded yet and may still change.
