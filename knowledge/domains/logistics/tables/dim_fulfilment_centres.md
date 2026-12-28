# dim_fulfilment_centres

## Traps

- It has no activity. Stock is in `fct_inventory_levels` and parcels in `fct_shipments`, both by `fulfilment_centre_id`. Aggregate each one first, then join, or the rows multiply.
- So far each shop keeps its stock in one centre only. Count distinct shops all the same, in case that changes.
- `city` is where the building is. It can be a suburb of the city in the centre's name.

## Joins

`fulfilment_centre_id` to `fct_shipments`, `fct_inventory_levels` and `fct_inventory_movements`. It is null there when the seller holds or ships the goods.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per fulfilment centre: the marketplace's own warehouses, which store and ship stock for shops that use fulfilment by the platform.

| Column | Description |
| --- | --- |
| `fulfilment_centre_id` | bigint. Primary key. |
| `market_code` | varchar. Market the centre serves. |
| `fulfilment_centre_code` | varchar. Short code used on labels, for example FC-VN-HCM. |
| `fulfilment_centre_name` | varchar. Full name of the centre. |
| `city` | varchar. City where the centre is. |
| `is_active` | boolean. False once the centre is closed. |
<!-- End of columns -->
