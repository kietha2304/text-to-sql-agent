# Commercial

What was sold: GMV, orders, AOV, cancellations, categories, brands, products, traffic and search. Also the
shared order, product, market and date tables that every domain uses.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/gmv.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `gmv` | Value of the goods sold in US dollars, after the seller's own discounts and before vouchers, coins and shipping. Only orders that were confirmed and not cancelled. Orders of the last weeks can still be cancelled. By category or product, use product_gmv. | A |
| `orders` | Orders that were confirmed and not cancelled. | A |
| `buyers` | Different users with an order that was confirmed and not cancelled. Never add it up over months or markets: a user who buys in two months counts in both. | A |
| `average_order_value` | GMV divided by orders, in US dollars. | A |
| `orders_per_buyer` | Orders divided by buyers in the same period. Longer periods give higher numbers, so compare periods of one length. | A |
| `gmv_per_buyer` | GMV divided by buyers in the same period, in US dollars: orders per buyer times average order value. | A |
| `buyer_spend` | What buyers paid in US dollars: goods less vouchers and coins, plus shipping. Only orders that were confirmed and not cancelled. Not GMV. | A |
| `completed_orders` | Orders the buyer received and kept. Orders take a week or more to complete, so recent ones are missing. | A |
| `gmv_growth_month_over_month` | Change of GMV against the month before, as a fraction. Group by metric_time__month. The running month is compared with a whole month, so it looks too low, and the first month has no value. | A |
| `gmv_growth_week_over_week` | Change of GMV against the week before, as a fraction. Group by metric_time__week. The running week looks too low. Sale days such as 11.11 make the week after them look bad. | A |
| `orders_growth_month_over_month` | Change of orders against the month before, as a fraction. Group by metric_time__month. The running month looks too low, and the first month has no value. | A |
| `buyers_growth_month_over_month` | Change of buyers against the month before, as a fraction. Group by metric_time__month. The running month looks too low, and the first month has no value. | A |
| `gmv_month_to_date` | GMV from the first of the month up to each day. Group by metric_time__day to compare the same day of two months. | A |
| `gmv_last_7_days` | GMV of the 7 days ending on each day, which evens out weekends. Group by metric_time__day. | A |
| `confirmed_orders` | Orders paid for or to be paid on delivery, including those cancelled later. The base of the cancellation rate, not a count of sales. | A |
| `gmv_before_cancellations` | Value of the goods in all confirmed orders in US dollars, cancelled ones included. Shows demand. About 8% above GMV. | A |
| `cancelled_orders` | Confirmed orders that were cancelled later, by anyone and for any reason, including failed deliveries and full returns. Orders never paid for are left out. | A |
| `cancelled_gmv` | Value of the goods in confirmed orders that were cancelled later, in US dollars. | A |
| `cancellation_rate` | Cancelled orders divided by confirmed orders, as a fraction, by the day of the order. The last weeks look too low, because their orders can still be cancelled. To see the reasons, use cancelled_orders by order__cancel_reason. | A |
| `product_gmv` | The same as GMV, added up from order lines, so it can be split by product, category, brand, price type and campaign. | B |
| `product_orders` | Orders with at least one line of the product or category. Never add it up over products or categories: an order with two of them counts in both. | B |
| `units_sold` | Pieces sold, on orders that were confirmed and not cancelled. | B |
| `units_per_order` | Units sold divided by the orders they are on. | B |
| `average_selling_price` | GMV divided by units sold, in US dollars. A change in what is bought moves it as much as a change in prices. | B |
| `products_sold` | Different products with at least one sale. Never add it up over months. | B |
| `seller_discount` | What sellers took off their original prices on goods sold, in US dollars. Vouchers and coins are not in it. | B |
| `seller_discount_rate` | Seller discount as a fraction of what the goods would have cost without it. | B |
| `impressions` | Times a product was shown in search, a feed or a page. Those of ads are included. The current day is still being counted. | C |
| `page_views` | Times a product page was opened. | C |
| `daily_visitors` | Visitors per product and day, added up. Not a number of people: someone who looks at two products, or on two days, counts twice. | C |
| `add_to_carts` | Times a product was put in a cart. | C |
| `view_rate` | Page views divided by impressions, as a fraction. | C |
| `add_to_cart_rate` | Add to carts divided by page views, as a fraction. | C |
| `view_to_order_rate` | Orders divided by page views of the same days, as a fraction. They are not linked by person. By product, use units_sold next to page_views. | D |
| `searches` | Searches buyers made. Only the most searched terms of each day are kept, so the total is too low. | E |
| `search_click_rate` | Clicks on search results divided by searches. Above 1 when buyers open several results. | E |
| `search_clicks` | Clicks on the results of the searches that are kept. | E |

### Group by and filter on

Every metric here: `metric_time`, `calendar_day`, `market`, `calendar_day__…`, `market__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `buyer`, `delivery_service`, `shop`, `buyer__…`, `delivery_service__…`, `order__…`, `shop__…`
- **B:** `buyer`, `order`, `platform_campaign`, `product`, `shop`, `buyer__…`, `order__…`, `order__delivery_service__…`, `order_line__…`, `platform_campaign__…`, `product__…`, `shop__…`
- **C:** `product`, `shop`, `product__…`, `product_day__…`, `shop__…`
- **D:** `shop`, `shop__…`
- **E:** `search_term__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`market__…`](tables/dim_markets.md) | `market_name` |
| [`order__…`](tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`order__delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | The same as `delivery_service__…` |
| [`order_line__…`](tables/fct_order_items.md) | `is_ad_attributed`, `is_campaign_price`, `is_cancelled`, `is_confirmed`, `order_date`, `price_source` |
| [`platform_campaign__…`](../marketing/tables/dim_platform_campaigns.md) | `campaign_name`, `campaign_type` |
| [`product__…`](tables/dim_products.md) | `brand_name`, `category_name`, `condition`, `is_authorised_brand`, `is_pre_order`, `level1_category_name`, `level2_category_name`, `product_status`, `product_title` |
| [`product_day__…`](tables/fct_product_daily.md) | `activity_date` |
| [`search_term__…`](tables/fct_search_keywords_daily.md) | `keyword`, `search_date` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [Headline numbers by month: GMV, orders, buyers, revenue, take rate](examples/headline_numbers_by_month.sql)
- [What drove the change in GMV between two months](examples/gmv_change_drivers.sql)
- [Sale days compared with normal days](examples/double_day_uplift.sql)
- [Cancellation rate by reason](examples/cancellation_rate_by_reason.sql)
- [Sales by what led to the order](examples/gmv_by_order_source.sql)
- [Sales and growth by category](examples/category_performance.sql)
- [Best-selling products, and how well they convert](examples/top_products.sql)
- [From being shown to being bought, by market](examples/traffic_to_order_funnel.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`fct_orders`](tables/fct_orders.md) | Order | Sales, buyers, cancellations, fees, and how far orders have got |
| [`fct_order_items`](tables/fct_order_items.md) | Order line | What sells: category, brand, product, price, and what led to it |
| [`fct_checkouts`](tables/fct_checkouts.md) | Checkout, which can be several orders | Whether checkouts get paid, and what a buyer paid in one go |
| [`fct_order_status_changes`](tables/fct_order_status_changes.md) | Status change of an order | How long each step takes |
| [`fct_product_daily`](tables/fct_product_daily.md) | Product and day | Product rankings, and from being shown to being bought |
| [`fct_product_traffic_daily`](tables/fct_product_traffic_daily.md) | Product and day | Traffic alone: views, visitors, add to carts, likes |
| [`fct_search_keywords_daily`](tables/fct_search_keywords_daily.md) | Market, day and search term | What buyers search for |
| [`dim_products`](tables/dim_products.md) | Listing, as it is now | Title, category, brand, status |
| [`dim_variants`](tables/dim_variants.md) | Version of a product | Its price now |
| [`dim_categories`](tables/dim_categories.md) | Level 3 category | The two levels above it |
| [`dim_brands`](tables/dim_brands.md) | Brand | Authorised brands, and how many products carry it |
| [`dim_markets`](tables/dim_markets.md) | Country site | Currency, time zone, tax |
| [`dim_dates`](tables/dim_dates.md) | Day | Double days, payday periods, weekends |
| [`dim_exchange_rates`](tables/dim_exchange_rates.md) | Currency and day | US dollar rates |

## 4. Not here

In another domain:

- finance: revenue and fees in detail
- growth: who the buyers are
- marketing: vouchers, campaigns, price changes
- sellers: shops
- logistics: delivery and returns

Not in the data:

- Targets, budgets and forecasts
- The cost of goods or the platform's running costs, so no profit
- Anything before the oldest order date
