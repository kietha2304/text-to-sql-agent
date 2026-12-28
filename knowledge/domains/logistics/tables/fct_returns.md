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
