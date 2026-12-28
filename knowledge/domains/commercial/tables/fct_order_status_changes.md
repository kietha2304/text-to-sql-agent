# fct_order_status_changes

One row per status change. Use it for when something happened, or how long an order stayed in a status.

## Traps

- **One order has several rows.** Count orders with `count(DISTINCT order_id)`.
- `change_date` is the day of the change, not of the order.
- The first row of an order has a null `from_status`, and so no `hours_since_previous_status`.
- For the usual times (to ship, to deliver, to complete), the columns on `fct_orders` are simpler.

## Joins

`order_id` to `fct_orders` for amounts, but add amounts up only after filtering to one `to_status`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row for every change of an order's status, with the order's buyer, shop and market. Rows are only ever added. change_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `status_change_id` | bigint. Primary key. |
| `order_id` | bigint. Order whose status changed. |
| `user_id` | bigint. The buyer of the order. |
| `shop_id` | bigint. The shop that sold the order. |
| `market_code` | varchar. Market the order was placed in. |
| `from_status` | varchar. Status before. Null for the row written when the order was placed. |
| `to_status` | varchar. Status after: unpaid, to_ship, shipped, delivered, completed or cancelled. |
| `change_date` | date. Calendar day the status changed. |
| `changed_at` | datetime. When the status changed. |
| `hours_since_previous_status` | double. Hours the order spent in the status before, to one decimal. Null for the order's first row. |
<!-- End of columns -->
