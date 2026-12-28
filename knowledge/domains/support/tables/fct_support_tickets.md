# fct_support_tickets

Requests to the marketplace's support team. Not chats with shops: those are in `fct_chats`.

## Traps

- **Resolution time looks too good for recent tickets.** Only resolved tickets have one, and the quick ones are resolved first. The last week can look a fifth faster than it will end up. Judge tickets opened at least two weeks ago.
- **The channel drives the first response.** Chat and phone are answered in about a quarter of an hour, email in about ten hours. An overall average mostly shows the share of email, so split by `contact_channel`.
- **Satisfaction covers under half of the tickets.** Say how many were rated, and never count a missing score as zero.
- **Resolved means `is_resolved`**, not `ticket_status = 'resolved'`: tickets move on to `closed` after some days, and nearly all are there.
- **Ticket volume grows with orders.** To say whether things got worse, divide by orders: count tickets by the month of the order, and use orders at least a month old, since tickets come up to several weeks later.
- Some tickets have no order: all account tickets, all seller tickets, and part of the payment and other ones.
- About a quarter of the tickets about an order concern a cancelled one. Filtering out cancelled orders hides them.

## Joins

`order_id` to `fct_orders`, left join, or tickets without an order are lost. An order can, rarely, have two tickets.
`shop_id` to `dim_shops`: for a buyer it is the shop complained about, for a seller their own, so filter `requester_type` first.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per request for help a buyer or seller sent to the marketplace's own support team. The market is that of the account that asked, and open_date is in that market's time zone.

| Column | Description |
| --- | --- |
| `ticket_id` | bigint. Primary key. |
| `requester_type` | varchar. buyer or seller. |
| `user_id` | bigint. Account that asked. |
| `shop_id` | bigint. Shop concerned: the asker's own shop for a seller, the shop complained about for a buyer. Null when no shop is involved. |
| `order_id` | bigint. Order the ticket is about. Null for general questions. |
| `market_code` | varchar. Market of the account that asked. |
| `ticket_category` | varchar. delivery, payment, refund, account, product, seller_dispute, payout or other. |
| `priority` | varchar. low, normal, high or urgent. |
| `contact_channel` | varchar. How the request came in: chat, email or phone. |
| `ticket_status` | varchar. open, pending (waiting for the asker), resolved or closed. |
| `is_resolved` | boolean. True when the status is resolved or closed. |
| `satisfaction_score` | int. The asker's rating of the help, 1 to 5. Null if not given. |
| `open_date` | date. Calendar day the ticket was opened. |
| `opened_at` | datetime. When the ticket was opened. |
| `first_response_at` | datetime. When an agent first answered. Null until then. |
| `resolved_at` | datetime. When the ticket was resolved. Null until then. |
| `hours_to_first_response` | double. Hours from opening to the first answer of an agent, to two decimals. Null until answered. |
| `hours_to_resolution` | double. Hours from opening to resolution, to two decimals. Null until resolved. |
<!-- End of columns -->
