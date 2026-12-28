# Sellers

The shops: who joins, who keeps selling, how well they serve buyers, and what the platform does when they break the rules.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/sellers.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `new_shops` | Shops by the day they were opened, whether or not they passed verification. |
| `active_shops` | Shops allowed to sell now, whether or not they do. |
| `selling_shops` | Different shops with an order that was confirmed and not cancelled. |
| `gmv_per_selling_shop` | GMV divided by selling shops in the same period, in US dollars. |
| `orders_per_selling_shop` | Orders divided by selling shops in the same period. |
| `shipped_orders` | Confirmed orders the carrier picked up, by the day of the order. |
| `late_shipments` | Shipped orders the seller handed over after the deadline, by the day of the order. |
| `late_shipment_rate` | Late shipments divided by shipped orders, as a fraction. |
| `average_hours_to_ship` | Hours from the order until the carrier picked it up, over orders picked up. |
| `seller_cancelled_orders` | Confirmed orders the seller did not fulfil. |
| `non_fulfilment_rate` | Orders cancelled by the seller divided by confirmed orders, as a fraction. |
| `chats` | Chats buyers started with shops. |
| `chats_answered_in_time` | Chats a person in the shop answered within 12 hours. |
| `chat_response_rate` | Chats answered in time divided by all chats, unanswered ones included, as a fraction. |
| `median_chat_response_minutes` | Half of the answered chats got their first answer within this many minutes. |
| `new_followers` | Times a user started to follow a shop, including follows undone later. |
| `penalties` | Penalties given to shops. |
| `penalty_points` | Points given to shops for breaking the rules. |
| `penalised_shops` | Different shops that got a penalty. |
| `penalty_points_per_1000_orders` | Penalty points for every 1,000 confirmed orders of the same period. |
| `suspended_shops` | Times a shop was suspended. |
| `closed_shops` | Times a shop was closed, by the seller or by the platform: split it by shop_status_change__changed_by. |
| `approved_listings` | Product listings that passed review. |
| `banned_listings` | Product listings the platform banned. |
<!-- End of metrics -->

## Start here

| Question | Use |
| --- | --- |
| How many shops there are, of which type and status | `dim_shops` |
| Sales, traffic, ads, chats and returns of a shop by day | `fct_shop_daily` |
| New shops: verified, listed, first sale | `dim_shops` with `fct_shop_status_changes`: [example](examples/new_shop_onboarding.sql) |
| Shops that keep selling | `dim_shops` with `fct_orders`: [example](examples/seller_retention_by_cohort.sql) |
| How much the top sellers hold | `fct_orders`: [example](examples/top_seller_share.sql) |
| Shop health, standing and the preferred badge | `fct_penalty_points` with `fct_orders` and `fct_chats`: [example](examples/shop_scorecard.sql) |
| Late shipments and seller cancellations | `fct_orders` with `dim_shops`: [example](examples/shop_type_performance.sql) |
| How fast shops answer buyers | `fct_chats` |
| Bans, suspensions and penalties | `fct_listing_status_changes`, `fct_shop_status_changes`, `fct_penalty_points` |

## Definitions

- **Active shop**: `shop_status = 'active'`, which only means allowed to sell. **Selling shop**: at least one order in the period, confirmed and not cancelled. Say which one you counted.
- **Late shipment rate**: orders with `is_late_shipment` divided by orders that were picked up (`shipped_at` is not null).
- **Hours to ship**: `hours_to_ship`, over orders picked up. Orders with a pre-order product take about four times as long by design (`is_pre_order` in `dim_products`), so compare shops without them.
- **Non-fulfilment rate**: confirmed orders with `cancelled_by = 'seller'` divided by all confirmed orders, cancelled ones included.
- **Chat response rate**: chats with `is_answered_in_time` divided by all chats, unanswered ones included.
- **Standing**, by penalty points in the calendar quarter: watch from 3, warned from 6, restricted from 12, otherwise good.
- **Preferred badge**, over the last 90 days: late shipments under 10%, non-fulfilment under 5%, chat response 80% or more, and a rating of 4.5 or more. A shop without one of the figures does not meet it.

## Tables

| Table | Use it for |
| --- | --- |
| [`dim_shops`](tables/dim_shops.md) | One shop as it is now: type, status, rating, programmes |
| [`fct_shop_daily`](tables/fct_shop_daily.md) | A shop's sales, traffic, ads, chats and returns by day |
| [`fct_chats`](tables/fct_chats.md) | One chat between a buyer and a shop |
| [`fct_shop_follows`](tables/fct_shop_follows.md) | Who follows which shop, and since when |
| [`fct_shop_status_changes`](tables/fct_shop_status_changes.md) | When a shop was verified, suspended or closed |
| [`fct_listing_status_changes`](tables/fct_listing_status_changes.md) | When a listing was approved, delisted or banned |
| [`fct_penalty_points`](tables/fct_penalty_points.md) | Penalties for breaking the rules |

## Related domains

Orders and products: commercial. Fees, payouts and wallets: finance. A shop's ads: ads. Delivery and returns: logistics.
Tickets sellers send to support: support.

## Not covered

- A shop's profit or the cost of its goods
- What a shop sells on other sites
- Which type, rating or programme a shop had in the past
- Sales before the oldest order date, so no true first sale for shops that joined earlier
- Why sellers leave, beyond the reason on the closure
- Listings that failed review: none are recorded

## Examples

- [New shops from opening to first sale](examples/new_shop_onboarding.sql)
- [Shops still selling some months after joining](examples/seller_retention_by_cohort.sql)
- [Share of sales held by the top sellers](examples/top_seller_share.sql)
- [Shop scorecard: standing and preferred criteria](examples/shop_scorecard.sql)
- [Standard, preferred and mall shops compared](examples/shop_type_performance.sql)
- [Cross-border shops against local ones](examples/cross_border_vs_local.sql)
- [How well shops answer chats](examples/chat_response_by_shop_type.sql)
- [Bans, suspensions and penalties by month](examples/moderation_by_month.sql)
