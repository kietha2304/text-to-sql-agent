# fct_parcel_scans

For the steps of a parcel's journey. For delivery times and failures use `fct_shipments`, which is far smaller.

## Traps

- **Count parcels with `count(distinct shipment_id)`.** One parcel has about four scans, and a second delivery attempt repeats `out_for_delivery`.
- **Hub scans are rare.** Nearly every cross-border parcel has an `arrived_at_hub` scan but only about 5% of domestic ones, and `departed_hub` is rarer still. Do not measure time in hubs or compare carriers on them.
- **`hours_since_previous_scan` is the time since whatever scan came before**, so for `out_for_delivery` it is mostly the whole journey from pickup.
- A date filter cuts parcels in two: their earlier scans fall outside. For whole journeys, choose parcels by `ship_date` in `fct_shipments`, then filter `scan_date` from that day on.
- A `delivery_attempt_failed` scan is one attempt, not a failed parcel: many are delivered on the next one.
- `location_city` is null for `lost`.

## Joins

`shipment_id` to `fct_shipments` (many scans per parcel, so do not add up shipping cost after that join).

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per scan of a parcel on its way, as the carrier reports it, with the parcel's order, shop, market and delivery service. Rows are only ever added. scan_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `tracking_event_id` | bigint. Primary key. |
| `shipment_id` | bigint. Parcel that was scanned. |
| `order_id` | bigint. Order in the parcel. |
| `shop_id` | bigint. The shop that sold the order. |
| `market_code` | varchar. Market the order was placed in. |
| `logistics_channel_id` | bigint. Delivery service carrying the parcel. |
| `carrier_name` | varchar. Name of the carrier. |
| `service_level` | varchar. economy, standard, express, same_day, or cross_border for parcels shipped from another country. |
| `event_code` | varchar. label_created, picked_up, arrived_at_hub, departed_hub, out_for_delivery, delivery_attempt_failed, delivered, returning_to_sender, returned_to_sender or lost. |
| `location_city` | varchar. City where the scan happened. |
| `scan_date` | date. Calendar day of the scan. |
| `scanned_at` | datetime. When the scan happened. |
| `hours_since_previous_scan` | double. Hours since the scan before on the same parcel, to one decimal. Null for the parcel's first scan. |
<!-- End of columns -->
