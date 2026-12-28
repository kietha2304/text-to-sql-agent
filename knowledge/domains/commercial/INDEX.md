# Commercial

What was sold: GMV, orders, AOV, cancellations, categories, brands, products, traffic and search. Also the
shared order, product, market and date tables that every domain uses.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/commercial.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `gmv` | Value of the goods sold in US dollars, after the seller's own discounts and before vouchers, coins and shipping. |
| `orders` | Orders that were confirmed and not cancelled. |
| `buyers` | Different users with an order that was confirmed and not cancelled. |
| `average_order_value` | GMV divided by orders, in US dollars. |
| `orders_per_buyer` | Orders divided by buyers in the same period. |
| `gmv_per_buyer` | GMV divided by buyers in the same period, in US dollars: orders per buyer times average order value. |
| `buyer_spend` | What buyers paid in US dollars: goods less vouchers and coins, plus shipping. |
| `completed_orders` | Orders the buyer received and kept. |
| `gmv_growth_month_over_month` | Change of GMV against the month before, as a fraction. |
| `gmv_growth_week_over_week` | Change of GMV against the week before, as a fraction. |
| `orders_growth_month_over_month` | Change of orders against the month before, as a fraction. |
| `buyers_growth_month_over_month` | Change of buyers against the month before, as a fraction. |
| `gmv_month_to_date` | GMV from the first of the month up to each day. |
| `gmv_last_7_days` | GMV of the 7 days ending on each day, which evens out weekends. |
| `confirmed_orders` | Orders paid for or to be paid on delivery, including those cancelled later. |
| `gmv_before_cancellations` | Value of the goods in all confirmed orders in US dollars, cancelled ones included. |
| `cancelled_orders` | Confirmed orders that were cancelled later, by anyone and for any reason, including failed deliveries and full returns. |
| `cancelled_gmv` | Value of the goods in confirmed orders that were cancelled later, in US dollars. |
| `cancellation_rate` | Cancelled orders divided by confirmed orders, as a fraction, by the day of the order. |
| `product_gmv` | The same as GMV, added up from order lines, so it can be split by product, category, brand, price type and campaign. |
| `product_orders` | Orders with at least one line of the product or category. |
| `units_sold` | Pieces sold, on orders that were confirmed and not cancelled. |
| `units_per_order` | Units sold divided by the orders they are on. |
| `average_selling_price` | GMV divided by units sold, in US dollars. |
| `products_sold` | Different products with at least one sale. |
| `seller_discount` | What sellers took off their original prices on goods sold, in US dollars. |
| `seller_discount_rate` | Seller discount as a fraction of what the goods would have cost without it. |
| `impressions` | Times a product was shown in search, a feed or a page. |
| `page_views` | Times a product page was opened. |
| `daily_visitors` | Visitors per product and day, added up. |
| `add_to_carts` | Times a product was put in a cart. |
| `view_rate` | Page views divided by impressions, as a fraction. |
| `add_to_cart_rate` | Add to carts divided by page views, as a fraction. |
| `view_to_order_rate` | Orders divided by page views of the same days, as a fraction. |
| `searches` | Searches buyers made. |
| `search_click_rate` | Clicks on search results divided by searches. |
| `search_clicks` | Clicks on the results of the searches that are kept. |
<!-- End of metrics -->

`gmv` comes from orders and has no product. For sales by category, brand or product, use `product_gmv`, which gives the same total.

## Start here

| Question | Use |
| --- | --- |
| GMV, orders, buyers, AOV, cancellations, by day, market or month | `fct_orders` |
| Revenue and take rate next to sales | `fct_orders` with `fct_settlements` and `fct_ad_daily`: [example](examples/headline_numbers_by_month.sql) |
| What sells: categories, brands, products | `fct_order_items` |
| Product rankings, and from being shown to being bought | `fct_product_daily` |
| How far orders have got, and how long each step takes | `fct_orders`, or `fct_order_status_changes` for each step |
| Whether checkouts get paid | `fct_checkouts` |
| What buyers search for | `fct_search_keywords_daily` |

## Tables

| Table | Use it for |
| --- | --- |
| [`fct_orders`](tables/fct_orders.md) | One order: status, amounts, fees, timings |
| [`fct_order_items`](tables/fct_order_items.md) | One order line: product, price, quantity, what led to it |
| [`fct_checkouts`](tables/fct_checkouts.md) | What a buyer paid in one go, across shops |
| [`fct_order_status_changes`](tables/fct_order_status_changes.md) | When an order moved from one status to another |
| [`fct_product_daily`](tables/fct_product_daily.md) | A product's sales, traffic and ads by day |
| [`fct_product_traffic_daily`](tables/fct_product_traffic_daily.md) | A product's views, add to carts and likes |
| [`fct_search_keywords_daily`](tables/fct_search_keywords_daily.md) | Search terms by day |
| [`dim_products`](tables/dim_products.md) | A listing: title, category, brand, status |
| [`dim_variants`](tables/dim_variants.md) | A variant's price now |
| [`dim_categories`](tables/dim_categories.md) | The three category levels |
| [`dim_brands`](tables/dim_brands.md) | Brands |
| [`dim_markets`](tables/dim_markets.md) | Markets, currencies, time zones, tax |
| [`dim_dates`](tables/dim_dates.md) | Calendar, double days and payday periods |
| [`dim_exchange_rates`](tables/dim_exchange_rates.md) | US dollar rates by day |

## Related domains

Revenue and fees in detail: finance. Who the buyers are: growth. Vouchers, campaigns and prices: marketing.
Shops: sellers. Delivery and returns: logistics.

## Not covered

- Targets, budgets and forecasts
- The cost of goods or the platform's running costs, so no profit
- Anything before the oldest order date

## Examples

- [Headline numbers by month: GMV, buyers, revenue, take rate](examples/headline_numbers_by_month.sql)
- [What drove the change in GMV between two months](examples/gmv_change_drivers.sql)
- [Sale days compared with normal days](examples/double_day_uplift.sql)
- [Cancellation rate by reason](examples/cancellation_rate_by_reason.sql)
- [Sales by what led to the order](examples/gmv_by_order_source.sql)
- [Sales and growth by category](examples/category_performance.sql)
- [Best-selling products](examples/top_products.sql)
- [From being shown to being bought](examples/traffic_to_order_funnel.sql)
