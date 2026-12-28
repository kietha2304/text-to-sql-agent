# fct_checkouts

One row per checkout: one payment by one buyer, for one or more shops.

## Traps

- **`total_amount` is what the buyer pays, not GMV**: vouchers and coins are taken off and shipping is added.
- There is no confirmed or cancelled flag here. For sales use `fct_orders`.
- **`is_paid` is false for cash on delivery until the courier collects the money**, so many unpaid COD checkouts are parcels on their way or cancelled orders, not buyers who dropped out. Judge payment success on prepaid methods only.
- `payment_method_type` is the method chosen at checkout.

## Joins

`checkout_id` to `fct_orders` and `fct_payments`. Both have several rows per checkout, so do not add up `total_amount` after joining.
