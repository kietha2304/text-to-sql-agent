# fct_live_sessions

One row per live stream, with its sales already added up. Unpaid and cancelled orders are already left out.

## Traps

- **About nine in ten sessions sold nothing**, and live sales are well under 1% of GMV. Show the share of sessions with a sale next to any average.
- **Never add up `total_viewers` as people.** The same user counts once in each session. Orders per viewer is `sum(orders) / sum(total_viewers)`.
- Only a few hundred shops go live. Say so before drawing conclusions about sellers in general.
- Sales are credited to the day of the session.

## Joins

`live_session_id` to `fct_order_items` for what was sold (filter `is_confirmed AND NOT is_cancelled` there), `shop_id` to `dim_shops`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per live-stream selling session held by a shop, with its audience and what was sold from it. Sales count the order lines bought from the stream, on confirmed orders that are not cancelled. session_date is the day the stream went live, in the market's time zone.

| Column | Description |
| --- | --- |
| `live_session_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop that held the session. |
| `market_code` | varchar. Market the shop sells in. |
| `title` | varchar. Title shown to viewers. |
| `session_date` | date. Calendar day the stream went live. |
| `started_at` | datetime. When the stream went live. |
| `ended_at` | datetime. When it ended. Null while it is live. |
| `duration_minutes` | double. Minutes from start to end, rounded to a whole minute. Null while the session is live. |
| `peak_viewers` | int. Most viewers watching at one moment. |
| `total_viewers` | int. Different users who watched. |
| `likes` | int. Likes given during the stream. |
| `comments` | int. Comments posted during the stream. |
| `orders` | bigint. Different orders with a line bought from the stream. 0 when none. |
| `units_sold` | bigint. Units on the lines bought from the stream. 0 when none. |
| `sales_amount` | decimal(35, 2). Value of those lines (unit price times quantity), in the market's currency. 0 when none. |
| `sales_amount_usd` | decimal(38, 2). sales_amount in US dollars, at the exchange rate of the day each order was placed. |
<!-- End of columns -->
