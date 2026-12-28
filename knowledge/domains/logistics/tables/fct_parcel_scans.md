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
