# Logistics

How parcels travel and what comes back: carriers, delivery times, failed deliveries, returns, disputes,
fulfilment centres and stock.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/parcels.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `parcels` | Parcels by the day the seller arranged shipment. | A |
| `delivered_parcels` | Parcels that reached the buyer. | A |
| `failed_deliveries` | Parcels that did not reach the buyer and go back to the seller. Lost parcels are not included. | A |
| `failed_delivery_rate` | Failed deliveries divided by all parcels, as a fraction. The last ten days look too low, because many parcels are still on their way. Cash on delivery causes nearly all of it: compare within parcel__is_cod. | A |
| `lost_parcels` | Parcels the carrier lost. | A |
| `cod_parcels` | Parcels the buyer pays for at the door. | A |
| `failed_cod_deliveries` | Cash on delivery parcels that did not reach the buyer. | A |
| `cod_refusal_rate` | Refused cash on delivery parcels divided by all of them, as a fraction. The last ten days look too low. | A |
| `on_time_deliveries` | Parcels delivered within the slowest delivery their service promises. | A |
| `on_time_delivery_rate` | On-time deliveries divided by delivered parcels, as a fraction. Promises differ by market and service level, so compare within one of each. | A |
| `average_days_in_transit` | Days from pick-up to delivery, delivered parcels only. The last ten days cover only the fast parcels. | A |
| `median_days_in_transit` | Half of the delivered parcels took this many days or fewer from pick-up to delivery. | A |
| `delivery_cost` | What carriers charge for every parcel sent, in US dollars, refused and lost ones included. | A |
| `delivery_cost_per_parcel` | Delivery cost divided by parcels, in US dollars. | A |
| `failed_delivery_cost` | What carriers charge for parcels that did not reach the buyer, in US dollars. | A |
| `return_requests` | Requests to return goods or get money back, by the day of the request. They are about orders of earlier weeks, so do not divide them by the orders of the same days: use unit_return_rate. | B |
| `refunded_returns` | Return requests that ended in a refund. | B |
| `return_acceptance_rate` | Refunded returns divided by return requests, as a fraction. Requests of the last two weeks can still be open. | B |
| `return_refund_amount` | Value of the refunds on return requests, in US dollars. | B |
| `disputed_returns` | Return requests the seller contested. | B |
| `return_dispute_rate` | Disputed returns divided by return requests, as a fraction. | B |
| `decided_disputes` | Disputed returns with an outcome: refunded or rejected. | B |
| `disputes_won_by_buyers` | Disputed returns that ended in a refund. | B |
| `buyer_win_rate` | Disputes won by buyers divided by decided disputes, as a fraction. | B |
| `average_hours_to_resolve_return` | Hours from the request to its outcome, resolved requests only. Goods sent back take about three times as long as a refund only: split by return_request__return_type. | B |
| `units_delivered` | Pieces on orders that were delivered, by the day of the order. Orders cancelled after a full return are included. The base of the unit return rate. | C |
| `units_refunded` | Pieces refunded on orders that were delivered, by the day of the order, whether or not the goods came back. | C |
| `unit_return_rate` | Units refunded divided by units delivered, as a fraction, by the day of the order. The first choice for return rates, also by product and category. The last month looks too low, because requests come about a week after the order. | C |

### Group by and filter on

Every metric here: `metric_time`, `buyer`, `calendar_day`, `market`, `order`, `shop`, `buyer__…`, `calendar_day__…`, `market__…`, `order__…`, `shop__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `delivery_service`, `fulfilment_centre`, `delivery_service__…`, `fulfilment_centre__…`, `parcel__…`
- **B:** `order__delivery_service__…`, `return_request__…`
- **C:** `platform_campaign`, `product`, `order__delivery_service__…`, `order_line__…`, `platform_campaign__…`, `product__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`delivery_service__…`](tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`fulfilment_centre__…`](tables/dim_fulfilment_centres.md) | `fulfilment_centre_name` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`order__delivery_service__…`](tables/dim_logistics_channels.md) | The same as `delivery_service__…` |
| [`order_line__…`](../commercial/tables/fct_order_items.md) | `is_ad_attributed`, `is_campaign_price`, `is_cancelled`, `is_confirmed`, `order_date`, `price_source` |
| [`parcel__…`](tables/fct_shipments.md) | `handover_method`, `is_cod`, `is_delivered`, `is_delivery_failed`, `is_on_time`, `ship_date`, `shipment_status` |
| [`platform_campaign__…`](../marketing/tables/dim_platform_campaigns.md) | `campaign_name`, `campaign_type` |
| [`product__…`](../commercial/tables/dim_products.md) | `brand_name`, `category_name`, `condition`, `is_authorised_brand`, `is_pre_order`, `level1_category_name`, `level2_category_name`, `product_status`, `product_title` |
| [`return_request__…`](tables/fct_returns.md) | `is_disputed`, `is_refunded`, `request_date`, `return_reason`, `return_status`, `return_type` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [Which carriers deliver best](examples/carrier_scorecard.sql)
- [What failed deliveries cost](examples/cost_of_failed_deliveries.sql)
- [Orders waiting to ship, and overdue](examples/orders_waiting_to_ship.sql)
- [Return rate by market](examples/return_rate_by_market.sql)
- [Return rate by category](examples/return_rate_by_category.sql)
- [Return reasons and disputes](examples/returns_and_disputes_by_reason.sql)
- [Stock now by category, and what is running out](examples/stock_health_by_category.sql)
- [How busy each fulfilment centre is](examples/fulfilment_centre_activity.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`fct_shipments`](tables/fct_shipments.md) | Parcel, which is one order | Delivery speed, failures, cost and late handover. The first choice |
| [`fct_parcel_scans`](tables/fct_parcel_scans.md) | Scan of a parcel on its way | Where a parcel is, and where time is lost |
| [`fct_returns`](tables/fct_returns.md) | Return or refund request | Reasons, outcomes and disputes |
| [`fct_inventory_levels`](tables/fct_inventory_levels.md) | Variant and place | Stock now: low, out of stock, value |
| [`fct_inventory_movements`](tables/fct_inventory_movements.md) | Change of a variant's stock | How stock changed |
| [`dim_logistics_channels`](tables/dim_logistics_channels.md) | Carrier and service level in a market | How many days it should take, and whether it takes cash on delivery |
| [`dim_fulfilment_centres`](tables/dim_fulfilment_centres.md) | Fulfilment centre | Its name, city and market |
| [`fct_orders`](../commercial/tables/fct_orders.md) in commercial | Order | Orders not shipped yet: they have no parcel |
| [`fct_order_items`](../commercial/tables/fct_order_items.md) in commercial | Order line | Returns by product: `returned_quantity` |

## 4. Not here

In another domain:

- commercial: orders, products, cancellations
- finance: shipping subsidy, cash on delivery payments, refunds
- sellers: shops and their service

Not in the data:

- What goods cost the seller, so stock value is at selling price
- Running costs, staff and capacity of the fulfilment centres
- Planned routes, couriers and delivery promises shown to the buyer
- Time at each hub: most domestic parcels have no hub scan
- Who caused a failed delivery, or the reason for it
