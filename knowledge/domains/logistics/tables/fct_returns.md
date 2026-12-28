# fct_returns

Return and refund requests. At most one per order so far.

## Traps

- **A request is not a return.** About four in five end in a refund: filter `is_refunded` for returns that went through, and say which you count.
- **Return rate is requests over delivered orders, both by the day of the order.** Requests come about a week after the order, so dividing the requests of a month by its orders mixes two groups. The newest month is always too low.
- **Dispute rate is `is_disputed` over all requests. Buyer win rate is disputed and refunded over disputed and either refunded or rejected.** Keep open disputes out of it. `return_status = 'disputed'` finds only the open ones.
- **Every rejected request was disputed**, so a rejection rate without disputes is always zero.
- **An order refunded in full ends as cancelled**, with `cancel_reason = 'returned'`. Sales without cancelled orders already leave it out: do not subtract its refund again.
- **Average hours to resolve depend on `return_type`.** Goods sent back take about three times as long as a refund only, when not disputed. Requests still open are not in the average.

## Joins

`order_id` to `fct_orders`, `return_id` to `fct_refunds`. There is no product here: for products or categories use `returned_quantity`
in `fct_order_items`, which counts refunded units only and has no reason.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per return or refund request a buyer raised after delivery, before the order completes. Requests in every status are here. request_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `return_id` | bigint. Primary key. |
| `order_id` | bigint. Order the request is about. |
| `user_id` | bigint. Buyer who raised it. |
| `shop_id` | bigint. The shop that sold the order. |
| `market_code` | varchar. Market the order was placed in. |
| `currency_code` | varchar. Currency of the amounts. |
| `return_type` | varchar. refund_only when the buyer keeps or never got the goods, return_and_refund when the goods go back. |
| `return_reason` | varchar. not_received, wrong_item, damaged, not_as_described, missing_parts, counterfeit or changed_mind. |
| `return_status` | varchar. requested, accepted by the seller, disputed by the seller and passed to the platform, refunded, rejected or cancelled by the buyer. |
| `is_disputed` | boolean. True when the seller contested the request and the platform had to decide. |
| `is_refunded` | boolean. True when the request ended in a refund. |
| `lines` | bigint. Order lines the request covers. |
| `units` | bigint. Units the request covers, summed over its lines. |
| `refund_amount` | decimal(16, 2). What the buyer gets back, in the market's currency. Zero until refunded. |
| `refund_amount_usd` | decimal(26, 2). refund_amount in US dollars, at the exchange rate of the day the order was placed. |
| `request_date` | date. Calendar day the buyer raised the request. |
| `requested_at` | datetime. When the buyer raised the request. |
| `resolved_at` | datetime. When it was refunded, rejected or cancelled. Null while open. |
| `hours_to_resolve` | double. Hours from the request to its resolution, to one decimal. Null while open. |
<!-- End of columns -->
