# dim_logistics_channels

## Traps

- **The same carrier is several rows**: one per market and service level. `carrier_name` alone mixes markets with different promises.
- **`max_days` is longer in some markets for the same service**, so on-time rates are not comparable across markets.
- `min_days` is not used for on time. Only `max_days` is.
- For the platform's own delivery against others, use `is_platform_owned` within `standard`: all its cross-border parcels are its own too.

## Joins

`logistics_channel_id` to `fct_shipments` and `fct_orders`. On an order it is what the buyer chose, even if nothing shipped.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per delivery service a buyer can choose in a market: a carrier at a service level.

| Column | Description |
| --- | --- |
| `logistics_channel_id` | bigint. Primary key. |
| `market_code` | varchar. Market the service delivers in. |
| `carrier_name` | varchar. Name of the carrier. |
| `service_level` | varchar. economy, standard, express, same_day, or cross_border for parcels shipped from another country. |
| `channel_name` | varchar. Carrier name and service level joined by a space, for labels. |
| `supports_cod` | boolean. True when the carrier collects cash on delivery. |
| `is_platform_owned` | boolean. True for the marketplace's own delivery arm. |
| `min_days` | int. Fastest delivery the service promises, in days after pickup. |
| `max_days` | int. Slowest delivery the service promises, in days after pickup. A parcel that takes longer is not on time. |
| `is_active` | boolean. False once the service is no longer offered. |
<!-- End of columns -->
