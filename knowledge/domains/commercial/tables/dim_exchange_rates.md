# dim_exchange_rates

One row per currency and day.

## Traps

- **You rarely need it.** Most amounts already have a `_usd` column.
- Join on both `date_day` and `currency_code`. Missing one of them multiplies rows.
- Multiply by `usd_rate` to get US dollars. Do not divide.
- When `is_carried_forward` is true, the day's own rate was not loaded yet and may still change.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per market currency and day: the US dollar rate used to add up amounts across markets. Covers every day from the first rate the finance system loaded to the day after the table was built (UTC), so that a market's local day is always covered. A day with no rate loaded yet takes the last rate before it. The key is date_day with currency_code.

| Column | Description |
| --- | --- |
| `date_day` | date. Day the rate applies to. |
| `currency_code` | varchar. ISO 4217 code of the currency. |
| `usd_rate` | decimal(18, 10). US dollars for one unit of the currency on that day. Null only for days before the first rate loaded for the currency. |
| `is_carried_forward` | boolean. True when no rate was loaded for the day and usd_rate is the last rate before it. |
<!-- End of columns -->
