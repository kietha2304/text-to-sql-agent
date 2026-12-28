# dim_fulfilment_centres

## Traps

- It has no activity. Stock is in `fct_inventory_levels` and parcels in `fct_shipments`, both by `fulfilment_centre_id`. Aggregate each one first, then join, or the rows multiply.
- So far each shop keeps its stock in one centre only. Count distinct shops all the same, in case that changes.
- `city` is where the building is. It can be a suburb of the city in the centre's name.

## Joins

`fulfilment_centre_id` to `fct_shipments`, `fct_inventory_levels` and `fct_inventory_movements`. It is null there when the seller holds or ships the goods.
