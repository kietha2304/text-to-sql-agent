# dim_logistics_channels

## Traps

- **The same carrier is several rows**: one per market and service level. `carrier_name` alone mixes markets with different promises.
- **`max_days` is longer in some markets for the same service**, so on-time rates are not comparable across markets.
- `min_days` is not used for on time. Only `max_days` is.
- For the platform's own delivery against others, use `is_platform_owned` within `standard`: all its cross-border parcels are its own too.

## Joins

`logistics_channel_id` to `fct_shipments` and `fct_orders`. On an order it is what the buyer chose, even if nothing shipped.
