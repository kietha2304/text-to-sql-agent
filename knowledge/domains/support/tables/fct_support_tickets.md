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
