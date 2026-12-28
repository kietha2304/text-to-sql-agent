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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per parcel. Each order is one parcel, created when the seller arranges shipment. ship_date is the day the seller arranged shipment, in the market's time zone.

| Column | Description |
| --- | --- |
| `shipment_id` | bigint. Primary key. |
| `order_id` | bigint. Order in the parcel. |
| `user_id` | bigint. The buyer of the order. |
| `shop_id` | bigint. The shop that sold the order. |
| `market_code` | varchar. Market the order was placed in. |
| `logistics_channel_id` | bigint. Delivery service carrying the parcel. |
| `carrier_name` | varchar. Name of the carrier. |
| `service_level` | varchar. economy, standard, express, same_day, or cross_border for parcels shipped from another country. |
| `shipment_status` | varchar. pending_pickup, in_transit, out_for_delivery, delivered, delivery_failed, returning, returned_to_sender or lost. |
| `is_delivered` | boolean. True when the status is delivered. |
| `is_delivery_failed` | boolean. True when the status is delivery_failed, returning or returned_to_sender: the parcel did not reach the buyer. A lost parcel is not counted here. |
| `handover_method` | varchar. How the parcel reaches the carrier: pickup at the seller, drop_off by the seller, or fulfilment_centre when the platform ships it. |
| `fulfilment_centre_id` | bigint. Fulfilment centre the parcel left from. Null when the seller shipped it. |
| `is_cod` | boolean. True when the buyer pays the courier in cash on delivery. |
| `cod_amount` | decimal(16, 2). Cash the courier has to collect, in the market's currency. Null unless cash on delivery. |
| `weight_grams` | int. Weight the carrier measured, in grams. |
| `shipping_cost` | decimal(14, 2). What the carrier charges for the parcel, in the market's currency. |
| `shipping_cost_usd` | decimal(24, 2). shipping_cost in US dollars, at the exchange rate of the day the order was placed. |
| `delivery_attempts` | int. Times the courier tried to deliver. |
| `failed_delivery_scans` | bigint. Scans of the parcel that record a failed delivery attempt. 0 when there is none. |
| `scans` | bigint. Tracking scans the carrier has reported for the parcel. 0 when none yet. |
| `ship_date` | date. Calendar day the seller arranged shipment. |
| `arranged_at` | datetime. When the seller arranged shipment. |
| `picked_up_at` | datetime. When the carrier took the parcel. |
| `delivered_at` | datetime. When it was delivered. |
| `is_late_shipment` | boolean. True when the carrier picked the parcel up after the order's ship-by deadline. Null until the parcel is picked up. |
| `days_in_transit` | double. Days from pickup to delivery, to two decimals. Null until delivered. |
| `is_on_time` | boolean. True when the parcel was delivered within the slowest delivery its service promises (max_days after pickup). Null until delivered. |
<!-- End of columns -->
