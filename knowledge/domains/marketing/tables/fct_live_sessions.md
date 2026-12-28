# fct_live_sessions

One row per live stream, with its sales already added up. Unpaid and cancelled orders are already left out.

## Traps

- **About nine in ten sessions sold nothing**, and live sales are well under 1% of GMV. Show the share of sessions with a sale next to any average.
- **Never add up `total_viewers` as people.** The same user counts once in each session. Orders per viewer is `sum(orders) / sum(total_viewers)`.
- Only a few hundred shops go live. Say so before drawing conclusions about sellers in general.
- Sales are credited to the day of the session.

## Joins

`live_session_id` to `fct_order_items` for what was sold (filter `is_confirmed AND NOT is_cancelled` there), `shop_id` to `dim_shops`.
