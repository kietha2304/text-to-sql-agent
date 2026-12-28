# Ads

Advertising that sellers buy on the marketplace: what it cost, what it returned, which keywords they bid on, and the
prepaid credit it is paid from. What sellers spend is advertising revenue for the platform.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/ad_revenue.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `ad_revenue` | What sellers spent on ads in US dollars, on the day of the click. | A |
| `ad_sales` | Sales within 7 days of a click on an ad, in US dollars, on the day of the click. Includes orders never paid for or cancelled later, so it is about 9% above real sales. Not a share of gmv: use ad_attributed_gmv for that. | A |
| `return_on_ad_spend` | Sales credited to ads divided by what sellers spent on them. The last 7 days look too low, because a click can still lead to an order. | A |
| `ad_impressions` | Times an ad was shown. Already part of impressions. | A |
| `ad_clicks` | Paid clicks on ads. | A |
| `ad_orders` | Orders within 7 days of a click on an ad, on the day of the click, including ones cancelled later. | A |
| `ad_click_through_rate` | Ad clicks divided by ad impressions, as a fraction. | A |
| `ad_conversion_rate` | Orders credited to ads divided by ad clicks, as a fraction. The last 7 days look too low. | A |
| `cost_per_click` | Ad spend divided by ad clicks, in US dollars. | A |
| `advertisers` | Different shops with an ad that was shown. Never add it up over months. | A |
| `ad_spend_per_advertiser` | Ad spend divided by advertisers in the same period, in US dollars. | A |
| `advertiser_share_of_selling_shops` | Advertisers divided by selling shops in the same period, as a fraction. |  |
| `ad_attributed_gmv` | The part of GMV that came from ad clicks, in US dollars, on the day of the order. Unpaid and cancelled orders are left out. | B |
| `ad_share_of_gmv` | GMV from ads divided by all GMV, as a fraction. | B |
| `ad_credit_top_ups` | Ad credit that sellers bought, in US dollars. Money received in advance, not revenue: see ad_revenue. | C |
| `free_ad_credit` | Ad credit the platform gave to sellers, in US dollars. | C |

### Group by and filter on

Every metric here: `metric_time`, `calendar_day`, `market`, `shop`, `calendar_day__…`, `market__…`, `shop__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `ad_campaign`, `product`, `ad_campaign__…`, `ad_result__…`, `product__…`
- **B:** `buyer`, `order`, `platform_campaign`, `product`, `buyer__…`, `order__…`, `order__delivery_service__…`, `order_line__…`, `platform_campaign__…`, `product__…`
- **C:** `ad_credit_transaction__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`ad_campaign__…`](tables/dim_ad_campaigns.md) | `ad_campaign_name`, `ad_campaign_status`, `bidding_strategy` |
| [`ad_credit_transaction__…`](tables/fct_ad_credit_transactions.md) | `transaction_date`, `transaction_type` |
| [`ad_result__…`](tables/fct_ad_daily.md) | `campaign_type`, `placement`, `stat_date` |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`order__delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`order_line__…`](../commercial/tables/fct_order_items.md) | `is_ad_attributed`, `is_campaign_price`, `is_cancelled`, `is_confirmed`, `order_date`, `price_source` |
| [`platform_campaign__…`](../marketing/tables/dim_platform_campaigns.md) | `campaign_name`, `campaign_type` |
| [`product__…`](../commercial/tables/dim_products.md) | `brand_name`, `category_name`, `condition`, `is_authorised_brand`, `is_pre_order`, `level1_category_name`, `level2_category_name`, `product_status`, `product_title` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [Ad spend and return by kind of campaign and month](examples/ad_results_by_campaign_type_monthly.sql)
- [Share of all sales that came from ads](examples/ad_sales_share_of_gmv_monthly.sql)
- [Shops that spend a lot on ads and get little back](examples/advertisers_with_low_return.sql)
- [What each keyword costs and sells](examples/keyword_return_on_ad_spend.sql)
- [Popular searches, and how often they lead to an ad click](examples/keyword_ads_vs_searches.sql)
- [Ad spend compared with top-ups](examples/ad_spend_vs_top_ups_monthly.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`fct_ad_daily`](tables/fct_ad_daily.md) | Ad, day and placement | Spend, clicks and sales. The first choice |
| [`fct_ad_clicks`](tables/fct_ad_clicks.md) | Paid click | Keywords, and who clicked |
| [`dim_ad_campaigns`](tables/dim_ad_campaigns.md) | Seller's ad campaign, as it is now | Budget, bidding and status |
| [`dim_ad_keywords`](tables/dim_ad_keywords.md) | Keyword and ad | Which ads bid on a search term, and how much |
| [`fct_ad_credit_transactions`](tables/fct_ad_credit_transactions.md) | Change of a shop's ad credit | Top-ups, free credit and credit used |

## 4. Not here

In another domain:

- commercial: sales, order lines, search terms
- finance: ad revenue next to fees
- marketing: affiliates, vouchers, and platform sale events, which are also called campaigns
- sellers: the shops themselves

Not in the data:

- Advertising outside the marketplace, or the platform's own advertising
- Impressions by keyword: they are only known by ad, so there is no click-through rate for a keyword
- Bids that lost, auction prices and ad position
- Past bids, budgets and statuses: only the current ones are kept
- Whether a buyer would have bought without the ad
