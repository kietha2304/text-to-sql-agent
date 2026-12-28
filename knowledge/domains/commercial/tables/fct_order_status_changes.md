# fct_order_status_changes

One row per status change. Use it for when something happened, or how long an order stayed in a status.

## Traps

- **One order has several rows.** Count orders with `count(DISTINCT order_id)`.
- `change_date` is the day of the change, not of the order.
- The first row of an order has a null `from_status`, and so no `hours_since_previous_status`.
- For the usual times (to ship, to deliver, to complete), the columns on `fct_orders` are simpler.

## Joins

`order_id` to `fct_orders` for amounts, but add amounts up only after filtering to one `to_status`.
