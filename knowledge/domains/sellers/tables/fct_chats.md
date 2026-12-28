# fct_chats

Chats between buyers and shops. Requests to the marketplace's own team are in `fct_support_tickets`.

## Traps

- **The response rate divides by all chats.** `is_answered_in_time` is false for unanswered chats, so average it over every row. Leaving unanswered chats out makes nearly every shop look perfect.
- **An automatic reply is not an answer.** `is_auto_replied` can be true while `is_answered` is false.
- **Response minutes cover answered chats only, and a few slow shops pull the average up.** For standard shops the average is over twice the median. Give the median, next to the response rate.
- **Shop types differ more than months do.** Mall and preferred shops answer in minutes, standard shops much later, so a change in the overall figure may only be a change in the mix.
- **Leave out the newest three days.** They show more chats, more of them answered and slower answers than any other days, so they are not comparable yet.

## Joins

`shop_id` to `dim_shops`. `order_id` to `fct_orders`, left join: nearly half of the chats come before any order.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per conversation between a buyer and a shop, with its message counts. The messages themselves are not kept. How fast a shop answers counts towards its standing. chat_date is in the time zone of the shop's market.

| Column | Description |
| --- | --- |
| `conversation_id` | bigint. Primary key. |
| `user_id` | bigint. Buyer who started the chat. |
| `shop_id` | bigint. Shop written to. |
| `market_code` | varchar. Market the shop sells in. |
| `order_id` | bigint. Order the chat is about. Null for a question before buying. |
| `is_pre_sale` | boolean. True when the chat is not about an order: a question before buying. |
| `buyer_messages` | int. Messages the buyer sent. |
| `shop_messages` | int. Messages a person at the shop sent. Zero when the shop never answered. |
| `is_answered` | boolean. True when a person at the shop sent at least one message. The shop's automatic reply does not count. |
| `is_auto_replied` | boolean. True when the shop's automatic reply answered first. |
| `first_response_seconds` | int. Seconds until a person at the shop first answered. Null when nobody did. |
| `first_response_minutes` | double. The same in minutes, to one decimal. Null when nobody answered. |
| `is_answered_in_time` | boolean. True when a person at the shop first answered within 12 hours, which is what the marketplace asks of a shop. False when nobody answered or the answer came later. |
| `chat_date` | date. Calendar day the buyer sent the first message. |
| `started_at` | datetime. When the buyer sent the first message. |
| `last_message_at` | datetime. When the last message was sent. |
<!-- End of columns -->
