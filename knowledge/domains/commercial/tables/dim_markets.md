# dim_markets

One row per country site.

## Traps

- `latest_usd_rate` is only today's rate. To convert past amounts use the `_usd` columns, or `dim_exchange_rates` on the right day.
- `launched_on` is years before the oldest order in the data. The data does not go back to the launch.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per country site the marketplace runs, with its currency, time zone, tax rate and latest US dollar rate.

| Column | Description |
| --- | --- |
| `market_code` | varchar. ISO 3166-1 alpha-2 code of the country. Primary key. |
| `market_name` | varchar. Country name in English. |
| `currency_code` | varchar. ISO 4217 code of the currency every price and payment in this market is in. |
| `timezone` | varchar. IANA time zone of the market, used for its business day. Dates in every table are calendar days in this time zone unless a description says otherwise. |
| `vat_rate` | decimal(5, 4). Value added tax included in prices in this market, as a fraction (0.1 = 10%). |
| `launched_on` | date. Date the marketplace opened in this country. |
| `latest_usd_rate` | decimal(18, 10). US dollars for one unit of the market's currency on the newest day in dim_exchange_rates. |
<!-- End of columns -->
