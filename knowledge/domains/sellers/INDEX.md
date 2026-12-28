# Sellers

The shops: who joins, who keeps selling, how well they serve buyers, and what the platform does when they break the rules.

## Terms

- **Active shop**: allowed to sell, `shop_status = 'active'`. **Selling shop**: had a sale in the period. Say which one
  you counted.
- **Late shipment**: `is_late_shipment`, out of orders picked up (`shipped_at` is not null).
- **Non-fulfilment**: `cancelled_by = 'seller'`, out of all confirmed orders, cancelled ones included.
- **Chat response**: `is_answered_in_time`, out of all chats, unanswered ones included.
- **Hours to ship**: compare shops without pre-orders (`is_pre_order` in `dim_products`), which take about four times as
  long by design.
- **Standing**, by penalty points in the calendar quarter: watch from 3, warned from 6, restricted from 12, otherwise good.
- **Preferred badge**, over the last 90 days: late shipments under 10%, non-fulfilment under 5%, chat response 80% or
  more, rating 4.5 or more. A shop without one of the figures does not meet it.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/new_shops.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `new_shops` | Shops by the day they were opened, whether or not they passed verification. |  |
| `active_shops` | Shops allowed to sell now, whether or not they do. There is no history: metric_time is the day they joined, so never use it for a trend. For shops that sell, use selling_shops. |  |
| `selling_shops` | Different shops with an order that was confirmed and not cancelled. Never add it up over months. | A |
| `gmv_per_selling_shop` | GMV divided by selling shops in the same period, in US dollars. A few large shops pull it up. | A |
| `orders_per_selling_shop` | Orders divided by selling shops in the same period. | A |
| `shipped_orders` | Confirmed orders the carrier picked up, by the day of the order. The base of the late shipment rate. | A |
| `late_shipments` | Shipped orders the seller handed over after the deadline, by the day of the order. | A |
| `late_shipment_rate` | Late shipments divided by shipped orders, as a fraction. A shop needs under 10% for the preferred badge. | A |
| `average_hours_to_ship` | Hours from the order until the carrier picked it up, over orders picked up. Pre-orders take about four times as long by design. | A |
| `seller_cancelled_orders` | Confirmed orders the seller did not fulfil. | A |
| `non_fulfilment_rate` | Orders cancelled by the seller divided by confirmed orders, as a fraction. A shop needs under 5% for the preferred badge. | A |
| `chats` | Chats buyers started with shops. Leave out the newest three days: they are not complete. | B |
| `chats_answered_in_time` | Chats a person in the shop answered within 12 hours. Automatic replies do not count. | B |
| `chat_response_rate` | Chats answered in time divided by all chats, unanswered ones included, as a fraction. A shop needs 80% for the preferred badge. | B |
| `median_chat_response_minutes` | Half of the answered chats got their first answer within this many minutes. Unanswered chats are not in it, so show the response rate next to it. | B |
| `new_followers` | Times a user started to follow a shop, including follows undone later. | C |
| `penalties` | Penalties given to shops. Only about a third of late shipments get one. | D |
| `penalty_points` | Points given to shops for breaking the rules. They count within a calendar quarter: watch from 3, warned from 6, restricted from 12. | D |
| `penalised_shops` | Different shops that got a penalty. Never add it up over months. | D |
| `penalty_points_per_1000_orders` | Penalty points for every 1,000 confirmed orders of the same period. Points grow with orders, so this is the fair way to compare shops. | E |
| `suspended_shops` | Times a shop was suspended. | F |
| `closed_shops` | Times a shop was closed, by the seller or by the platform: split it by shop_status_change__changed_by. | F |
| `approved_listings` | Product listings that passed review. | G |
| `banned_listings` | Product listings the platform banned. For the reasons, use listing_status_change__reason. | G |

### Group by and filter on

Every metric here: `metric_time`, `calendar_day`, `market`, `calendar_day__…`, `market__…`, `shop__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `buyer`, `delivery_service`, `shop`, `buyer__…`, `delivery_service__…`, `order__…`
- **B:** `buyer`, `shop`, `buyer__…`, `chat__…`
- **C:** `buyer`, `shop`, `buyer__…`, `shop_follow__…`
- **D:** `shop`, `penalty__…`
- **E:** `shop`
- **F:** `shop`, `shop_status_change__…`
- **G:** `product`, `shop`, `listing_status_change__…`, `product__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`chat__…`](tables/fct_chats.md) | `chat_date`, `is_answered`, `is_answered_in_time`, `is_auto_replied`, `is_pre_sale` |
| [`delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`listing_status_change__…`](tables/fct_listing_status_changes.md) | `change_date`, `from_status`, `reason`, `to_status` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`penalty__…`](tables/fct_penalty_points.md) | `issue_date`, `violation_type` |
| [`product__…`](../commercial/tables/dim_products.md) | `brand_name`, `category_name`, `condition`, `is_authorised_brand`, `is_pre_order`, `level1_category_name`, `level2_category_name`, `product_status`, `product_title` |
| [`shop__…`](tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
| [`shop_follow__…`](tables/fct_shop_follows.md) | `follow_date`, `is_active` |
| [`shop_status_change__…`](tables/fct_shop_status_changes.md) | `change_date`, `changed_by`, `from_status`, `reason`, `to_status` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [New shops from opening to first sale](examples/new_shop_onboarding.sql)
- [Shops still selling some months after joining](examples/seller_retention_by_cohort.sql)
- [Share of sales held by the top sellers](examples/top_seller_share.sql)
- [Shop scorecard: standing and preferred criteria](examples/shop_scorecard.sql)
- [Standard, preferred and mall shops compared](examples/shop_type_performance.sql)
- [Cross-border shops against local ones](examples/cross_border_vs_local.sql)
- [How well shops answer chats](examples/chat_response_by_shop_type.sql)
- [Bans, suspensions and penalties by month](examples/moderation_by_month.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`dim_shops`](tables/dim_shops.md) | Shop, as it is now | Type, status, rating, programmes |
| [`fct_shop_daily`](tables/fct_shop_daily.md) | Shop and day | A shop's sales, traffic, ads, chats and returns side by side |
| [`fct_chats`](tables/fct_chats.md) | Chat between a buyer and a shop | How fast shops answer |
| [`fct_shop_follows`](tables/fct_shop_follows.md) | User following a shop | Followers, now and in the past |
| [`fct_shop_status_changes`](tables/fct_shop_status_changes.md) | Status change of a shop | Verification, suspensions and closures |
| [`fct_listing_status_changes`](tables/fct_listing_status_changes.md) | Status change of a listing | Approvals, delistings and bans |
| [`fct_penalty_points`](tables/fct_penalty_points.md) | Penalty | Which rules shops break |
| [`fct_orders`](../commercial/tables/fct_orders.md) in commercial | Order | Late shipments and seller cancellations |

## 4. Not here

In another domain:

- commercial: orders, products
- finance: fees, payouts, wallets
- ads: a shop's ads
- logistics: delivery and returns
- support: tickets sellers send to support

Not in the data:

- A shop's profit or the cost of its goods
- What a shop sells on other sites
- Which type, rating or programme a shop had in the past
- Sales before the oldest order date, so no true first sale for shops that joined earlier
- Why sellers leave, beyond the reason on the closure
- Listings that failed review: none are recorded
