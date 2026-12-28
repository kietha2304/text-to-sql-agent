# dim_markets

One row per country site.

## Traps

- `latest_usd_rate` is only today's rate. To convert past amounts use the `_usd` columns, or `dim_exchange_rates` on the right day.
- `launched_on` is years before the oldest order in the data. The data does not go back to the launch.
