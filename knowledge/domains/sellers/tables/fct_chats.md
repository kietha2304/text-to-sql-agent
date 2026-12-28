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
