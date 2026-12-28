# fct_inventory_movements

For how stock changed. For stock now use `fct_inventory_levels`; for units sold use `fct_order_items`.

## Traps

- **`sale` is not sales.** It is recorded when the order is placed, unpaid and later cancelled orders included.
- **`cancellation` is wider than it sounds**: it also returns stock for parcels that could not be delivered and for orders never paid for.
- **`return` is only goods sent back.** Requests refunded without the goods have no row, so it undercounts returns.
- **Restocks go back before the first order**, so the oldest rows are opening stock. Start trends at the oldest order date.
- Stock on a past day is the sum of `quantity` for the variant from the very first row up to that day. Do not filter the start date for that. Up to now this agrees with `fct_inventory_levels` for nearly every variant; the few differences are recent changes.
- `quantity` is negative for a sale. Adding up all types gives the net change, not a volume.

## Joins

`order_item_id` to `fct_order_items` (a line can have a sale and a cancellation or return), `variant_id` to `dim_variants`. There is no `market_code`: get it from `dim_products` or `dim_shops`.
