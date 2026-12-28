# Support

Requests to the marketplace's own support team, and the ratings buyers give products.
Both tables are at the level of one ticket or one review. The examples show how the platform reports on them.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/support.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `support_tickets` | Requests for help to the marketplace's own team, from buyers and sellers. |
| `resolved_tickets` | Support tickets that were solved, by the day they were opened. |
| `ticket_resolution_rate` | Resolved tickets divided by all, as a fraction. |
| `open_tickets` | Support tickets not solved yet, by the day they were opened. |
| `average_hours_to_first_response` | Hours until support first answered. |
| `median_hours_to_first_response` | Half of the answered tickets got their first answer within this many hours. |
| `average_hours_to_resolution` | Hours until a ticket was solved, solved tickets only. |
| `support_satisfaction` | Average score, 1 to 5, over the tickets that were rated. |
| `rated_tickets` | Support tickets the asker gave a score. |
| `ticket_rated_share` | Rated tickets divided by all, as a fraction. |
| `reviews` | Product ratings buyers can see, by the day of the review. |
| `average_rating` | Average of the ratings buyers can see, 1 to 5. |
| `low_ratings` | Published reviews with 1 or 2 stars. |
| `low_rating_share` | Low ratings divided by reviews, as a fraction. |
| `reviews_with_reply` | Published reviews the seller answered. |
| `seller_reply_rate` | Reviews with a reply divided by reviews, as a fraction. |
<!-- End of metrics -->

## Start here

| Question | Use |
| --- | --- |
| Ticket volume, response and resolution times, satisfaction | `fct_support_tickets`: [example](examples/support_kpis_weekly.sql) |
| What people contact support about | `fct_support_tickets`: [example](examples/ticket_topics.sql) |
| How many orders lead to a ticket | `fct_orders` with `fct_support_tickets`: [example](examples/contact_rate_by_market.sql) |
| Product ratings by category, product or shop | `fct_product_reviews`: [example](examples/ratings_by_category.sql) |
| How fast sellers answer buyers | `fct_chats`, in sellers |

## Tables

| Table | Use it for |
| --- | --- |
| [`fct_support_tickets`](tables/fct_support_tickets.md) | One request to the support team, from a buyer or a seller |
| [`fct_product_reviews`](tables/fct_product_reviews.md) | One product rating by a buyer |

## Related domains

Chats between buyers and shops: sellers. Return and refund requests: logistics. Orders behind the tickets: commercial.

## Not covered

- Which agent or team handled a ticket, and how many agents were at work
- What was written in tickets and reviews
- Tickets that were reopened or passed on: only the present status is kept
- A response time target for the support team. The 12 hours in `fct_chats` is for shops
- What support costs

## Examples

- [Support figures by week](examples/support_kpis_weekly.sql)
- [What people contact support about, and what changed](examples/ticket_topics.sql)
- [Response time by channel and priority](examples/response_time_by_channel.sql)
- [Share of orders with a ticket, by market](examples/contact_rate_by_market.sql)
- [Tickets still open, by age](examples/open_tickets_by_age.sql)
- [Product ratings by category](examples/ratings_by_category.sql)
