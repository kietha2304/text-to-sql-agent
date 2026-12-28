# fct_shipments

The first choice for delivery questions. One row per parcel, and one parcel per order.

## Traps

- **Only orders whose shipment was arranged are here.** Orders still waiting, overdue ones included, are in `fct_orders` with `order_status = 'to_ship'`.
- **Failed delivery rate is `is_delivery_failed` over all parcels.** `lost` is a separate status: name it if you add it.
- **Cash on delivery drives failures.** It is well over 90% of failed parcels, and is refused about 8% of the time against under 1% for prepaid. Carriers that do not take it look better, so compare within `is_cod`.
- **`is_delivered` does not mean kept.** A fully returned order stays delivered here and is cancelled in `fct_orders`.
- **On-time rate is `is_on_time` over delivered parcels, against the promise of the service** (`max_days`). An express parcel can be late and still faster than an economy one on time. Compare within a market and service level.
- **The last ten days or so mislead** (longer for cross-border). Many parcels are still moving, so failures are too low and the average days in transit cover only the fast ones.
- **`is_late_shipment` is about the seller, `is_on_time` about the carrier.** Parcels from fulfilment centres are almost never late, so split by `handover_method` when judging sellers.

## Joins

`order_id` to `fct_orders`, `logistics_channel_id` to `dim_logistics_channels`, `fulfilment_centre_id` to `dim_fulfilment_centres`.
`shipping_cost` covers every parcel, so it is higher than the shipping cost in `fct_settlements`, which has completed orders only.
