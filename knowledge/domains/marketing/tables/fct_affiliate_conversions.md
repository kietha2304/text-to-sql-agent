# fct_affiliate_conversions

Sales through affiliates and what they cost. One row per order line, not per order.

## Traps

- **Leave out `rejected` for sales.** Those orders were cancelled, sent back in full or never paid for. With them, affiliate sales come out about 9% too high. Without them, sales match `fct_orders` with `order_source = 'affiliate'`.
- **`commission_amount` is filled in for every status.** Commission owed or paid is `conversion_status IN ('approved', 'paid')`. Already paid out is `paid` only.
- **Recent months look cheap**, because part of the commission is still `pending`. For a commission rate, take commission and sales of the same statuses: all but `rejected`.
- **Count orders with `count(DISTINCT order_id)`**: nearly half the orders have several lines.
- Rejection rate is rejected rows divided by all rows. It still rises for recent weeks.
- A line can also be credited to an ad click (`is_ad_attributed` on `fct_order_items`). Do not add affiliate and ad sales together.
- `affiliate_tier` is the tier now, so past months change when an affiliate moves up.

## Joins

`affiliate_id` to `dim_affiliates`, `order_item_id` to `fct_order_items` (one to one). `order_id` to `fct_orders` repeats the order for each line.
