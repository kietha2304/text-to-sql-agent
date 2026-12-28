# Support

Requests to the marketplace's own support team, and the ratings buyers give products.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/support_tickets.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `support_tickets` | Requests for help to the marketplace's own team, from buyers and sellers. The number grows with orders. | A |
| `resolved_tickets` | Support tickets that were solved, by the day they were opened. | A |
| `ticket_resolution_rate` | Resolved tickets divided by all, as a fraction. Tickets of the last two weeks can still be open. | A |
| `open_tickets` | Support tickets not solved yet, by the day they were opened. | A |
| `average_hours_to_first_response` | Hours until support first answered. Chat and phone take about a quarter of an hour and email about ten hours, so split it by ticket__contact_channel. | A |
| `median_hours_to_first_response` | Half of the answered tickets got their first answer within this many hours. | A |
| `average_hours_to_resolution` | Hours until a ticket was solved, solved tickets only. Looks too good for the last two weeks, because quick ones are solved first. | A |
| `support_satisfaction` | Average score, 1 to 5, over the tickets that were rated. Under half are: show ticket_rated_share next to it. | A |
| `rated_tickets` | Support tickets the asker gave a score. | A |
| `ticket_rated_share` | Rated tickets divided by all, as a fraction. | A |
| `reviews` | Product ratings buyers can see, by the day of the review. That is about 11 days after the order. Only about one order line in four is rated. | B |
| `average_rating` | Average of the ratings buyers can see, 1 to 5. Months and categories differ by a few hundredths, so do not present that as a finding. | B |
| `low_ratings` | Published reviews with 1 or 2 stars. | B |
| `low_rating_share` | Low ratings divided by reviews, as a fraction. | B |
| `reviews_with_reply` | Published reviews the seller answered. | B |
| `seller_reply_rate` | Reviews with a reply divided by reviews, as a fraction. | B |

### Group by and filter on

Every metric here: `metric_time`, `buyer`, `calendar_day`, `market`, `shop`, `buyer__…`, `calendar_day__…`, `market__…`, `shop__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `order`, `order__…`, `order__delivery_service__…`, `ticket__…`
- **B:** `product`, `product__…`, `review__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`order__delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`product__…`](../commercial/tables/dim_products.md) | `brand_name`, `category_name`, `condition`, `is_authorised_brand`, `is_pre_order`, `level1_category_name`, `level2_category_name`, `product_status`, `product_title` |
| [`review__…`](tables/fct_product_reviews.md) | `has_comment`, `has_media`, `has_seller_reply`, `is_published`, `rating`, `review_date` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
| [`ticket__…`](tables/fct_support_tickets.md) | `contact_channel`, `is_resolved`, `open_date`, `priority`, `requester_type`, `ticket_category`, `ticket_status` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [Support figures by week](examples/support_kpis_weekly.sql)
- [What people contact support about, and what changed](examples/ticket_topics.sql)
- [Response time by channel and priority](examples/response_time_by_channel.sql)
- [Share of orders with a ticket, by market](examples/contact_rate_by_market.sql)
- [Tickets still open, by age](examples/open_tickets_by_age.sql)
- [Product ratings by category](examples/ratings_by_category.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`fct_support_tickets`](tables/fct_support_tickets.md) | Request to the support team, from a buyer or a seller | Volume, topics, response and resolution times, satisfaction |
| [`fct_product_reviews`](tables/fct_product_reviews.md) | Product rating by a buyer | Ratings by category, product or shop |

## 4. Not here

In another domain:

- sellers: chats between buyers and shops, and how fast shops answer
- logistics: return and refund requests
- commercial: orders behind the tickets

Not in the data:

- Which agent or team handled a ticket, and how many agents were at work
- What was written in tickets and reviews
- Tickets that were reopened or passed on: only the present status is kept
- A response time target for the support team. The 12 hours in `fct_chats` is for shops
- What support costs
