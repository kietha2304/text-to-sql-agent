# fct_orders

The source for GMV, orders, buyers and AOV. One row per order, one shop per order.

## Traps

- **It holds every order.** For sales, filter `is_confirmed AND NOT is_cancelled`. Without it, sales come out about 9% too high.
- **One checkout can make several orders.** For what a buyer paid in one go, use `fct_checkouts`.
- **`items_amount` is GMV; `total_amount` is what the buyer paid**, after vouchers and coins and with shipping.
- **Fee and escrow columns are null until the order settles**, so recent orders look as if they earned nothing. For revenue by month use `fct_settlements`, by `release_date`.
- **For new buyers use `first_order_date` in `dim_buyers`**, not `is_first_order`, which stays true if that order is cancelled later and so counts slightly too many.
- **A cancelled order can have been shipped.** Failed deliveries and returned parcels end as cancelled, and are more than half of all cancellations.
- `cancel_reason = 'payment_timeout'` means the buyer never paid. `is_confirmed` already leaves those orders out.
- Buyers and shops cannot be added up over days or months. Count them again for the whole period.
- `is_late_shipment` is null until pickup. An overdue parcel that has not shipped is not counted as late.

## Joins

`shop_id` to `dim_shops`, `user_id` to `dim_buyers`, `order_id` to `fct_order_items` (several rows per order, so do not add up order amounts after that join).
