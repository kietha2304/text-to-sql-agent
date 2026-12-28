# Marketing

What the platform and its sellers do to sell more: vouchers, platform campaigns, sellers' own promotions, affiliates,
live streams, loyalty coins and price changes.

## 1. Metrics

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/voucher_cost.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `voucher_cost` | What vouchers took off orders in US dollars, whoever paid. Only orders that were confirmed and not cancelled. Split it by voucher_use__funded_by. | A |
| `platform_voucher_cost` | The part of voucher cost the platform pays, in US dollars. Free shipping is in it, so never add shipping_subsidy. | A |
| `shop_voucher_cost` | The part of voucher cost that shops pay for their own vouchers, in US dollars. | A |
| `orders_with_voucher` | Orders sold with at least one voucher, each counted once. Never add it up over kinds of voucher: an order can carry three. | A |
| `voucher_share_of_orders` | Orders with a voucher divided by orders, as a fraction. | B |
| `platform_voucher_cost_rate` | Voucher cost to the platform divided by GMV, as a fraction. | B |
| `vouchers_claimed` | Vouchers users saved to use later, by the day they were claimed. | C |
| `vouchers_used` | Claimed vouchers that were used on an order, by the day they were claimed. Orders never paid for or cancelled later count too. | C |
| `voucher_use_rate` | Claimed vouchers used divided by vouchers claimed, as a fraction. | C |
| `campaign_gmv` | GMV of goods bought at a platform campaign's price, in US dollars. By campaign, use platform_campaign__campaign_name. Says nothing about what would have sold anyway. | D |
| `campaign_share_of_gmv` | Campaign GMV divided by all GMV of the period, as a fraction. | D |
| `campaign_offers` | Variants approved for a platform campaign, by the day they were enrolled. A variant in two campaigns counts twice. | E |
| `shops_in_campaigns` | Different shops with an approved offer in a platform campaign. Never add it up over campaigns or months. | E |
| `average_campaign_discount` | How far campaign prices are below list prices on average, as a fraction, over approved offers. Not weighted by sales. | E |
| `price_changes` | Times a variant's price went up or down. First prices are left out. Split it by price_change__direction or price_change__change_reason. | F |
| `affiliate_sales` | Sales through affiliates' links in US dollars, by the day of the order. Rejected ones, on orders cancelled or returned, are left out. Can overlap with ad sales, so never add the two. | G |
| `affiliate_orders` | Orders through affiliates' links, each counted once, rejected ones left out. | G |
| `affiliate_share_of_gmv` | Affiliate sales divided by GMV, as a fraction. | H |
| `affiliate_commission` | Commission owed or paid to affiliates in US dollars, by the day of the order. Commission still pending is not in it, so recent months look cheap. | G |
| `affiliate_commission_with_pending` | Commission on all affiliate sales that were not rejected, in US dollars. The top of the commission rate. | G |
| `affiliate_commission_rate` | Commission divided by sales, as a fraction, over all affiliate sales that were not rejected. | G |
| `affiliate_conversions` | Order lines bought through an affiliate's link, in every status. | G |
| `rejected_affiliate_conversions` | Affiliate conversions that earn nothing, because the order was never paid, cancelled or returned. | G |
| `affiliate_rejection_rate` | Rejected conversions divided by all, as a fraction. Still rises for recent weeks. | G |
| `selling_affiliates` | Different affiliates with a sale that was not rejected. Never add it up over months. | G |
| `live_sessions` | Live streams held by shops. Only a few hundred shops go live. | I |
| `live_sessions_with_sale` | Live streams that sold something. | I |
| `live_session_success_rate` | Live sessions with a sale divided by all, as a fraction. About one in ten. | I |
| `live_sales` | Sales from live streams in US dollars, on the day of the stream. Unpaid and cancelled orders are left out. Well under 1% of GMV. | I |
| `live_orders` | Orders from live streams, on the day of the stream. | I |
| `live_views` | Viewers of each live stream, added up. Not a number of people: someone who watches two streams counts twice. | I |
| `live_orders_per_view` | Live orders divided by viewers, as a fraction. | I |
| `coins_earned` | Coins given for completed orders, reviews and check-ins. Multiply by 0.01 for US dollars. Not a cost until they are spent. | J |
| `coins_spent` | Coins spent at checkout, less those given back on cancelled orders. Multiply by 0.01 for US dollars. | J |
| `coins_expired` | Coins that ran out before they were spent. Starts about three months into the data. | J |
| `coins_outstanding` | Coins users still held at the end of each day, or at the end of the period with another grain. Multiply by 0.01 for what the platform may still have to pay in US dollars. A filter on metric_time only hides rows: the balance always counts the whole history. | J |

### Group by and filter on

Every metric here: `metric_time`, `calendar_day`, `market`, `calendar_day__…`, `market__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `buyer`, `order`, `shop`, `voucher`, `buyer__…`, `order__…`, `order__delivery_service__…`, `shop__…`, `voucher__…`, `voucher_use__…`
- **B:** `buyer`, `shop`, `buyer__…`, `order__…`, `shop__…`
- **C:** `buyer`, `voucher`, `buyer__…`, `voucher__…`, `voucher_claim__…`
- **D:** `buyer`, `order`, `platform_campaign`, `product`, `shop`, `buyer__…`, `order__…`, `order__delivery_service__…`, `order_line__…`, `platform_campaign__…`, `product__…`, `shop__…`
- **E:** `platform_campaign`, `product`, `shop`, `campaign_enrolment__…`, `platform_campaign__…`, `product__…`, `shop__…`
- **F:** `product`, `shop`, `price_change__…`, `product__…`, `shop__…`
- **G:** `affiliate`, `order`, `product`, `shop`, `affiliate__…`, `affiliate_conversion__…`, `order__…`, `order__buyer__…`, `order__delivery_service__…`, `product__…`, `shop__…`
- **H:** `shop`, `order__…`, `shop__…`
- **I:** `shop`, `live_session__…`, `shop__…`
- **J:** `buyer`, `buyer__…`, `coin_change__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`affiliate__…`](tables/dim_affiliates.md) | `main_channel`, `tier` |
| [`affiliate_conversion__…`](tables/fct_affiliate_conversions.md) | `conversion_status`, `order_date` |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`campaign_enrolment__…`](tables/fct_campaign_enrolments.md) | `enrolment_date`, `is_approved` |
| [`coin_change__…`](tables/fct_coin_transactions.md) | `transaction_date`, `transaction_type` |
| [`live_session__…`](tables/fct_live_sessions.md) | `has_sale`, `session_date` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`order__buyer__…`](../growth/tables/dim_users.md) | The same as `buyer__…` |
| [`order__delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`order_line__…`](../commercial/tables/fct_order_items.md) | `is_ad_attributed`, `is_campaign_price`, `is_cancelled`, `is_confirmed`, `order_date`, `price_source` |
| [`platform_campaign__…`](tables/dim_platform_campaigns.md) | `campaign_name`, `campaign_type` |
| [`price_change__…`](tables/fct_product_price_changes.md) | `change_date`, `change_reason`, `direction` |
| [`product__…`](../commercial/tables/dim_products.md) | `brand_name`, `category_name`, `condition`, `is_authorised_brand`, `is_pre_order`, `level1_category_name`, `level2_category_name`, `product_status`, `product_title` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
| [`voucher__…`](tables/dim_vouchers.md) | `voucher_code` |
| [`voucher_claim__…`](tables/fct_voucher_claims.md) | `claim_date`, `claim_status`, `is_used`, `issuer_type`, `voucher_type` |
| [`voucher_use__…`](tables/fct_voucher_uses.md) | `funded_by`, `is_cancelled`, `is_confirmed`, `order_date`, `voucher_type` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [What vouchers cost, who pays, and how many orders use one](examples/voucher_cost_by_payer_monthly.sql)
- [Vouchers issued, claimed and used](examples/voucher_claims_and_uses.sql)
- [What each platform campaign sold](examples/campaign_results.sql)
- [Campaign days compared with normal days](examples/campaign_uplift_by_type.sql)
- [Sales at regular, campaign and promotion prices](examples/sales_by_price_type_monthly.sql)
- [Affiliate sales and commission by status](examples/affiliate_commission_by_status_monthly.sql)
- [Best affiliates in each market](examples/top_affiliates_90_days.sql)
- [Coins held, spent and expired](examples/coin_liability_monthly.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`fct_voucher_uses`](tables/fct_voucher_uses.md) | Voucher used on an order | What vouchers cost, and who pays |
| [`fct_voucher_claims`](tables/fct_voucher_claims.md) | Voucher saved by a user | Whether and when it was used |
| [`dim_vouchers`](tables/dim_vouchers.md) | Voucher | Issuer, terms, and totals claimed and used |
| [`dim_platform_campaigns`](tables/dim_platform_campaigns.md) | Platform sale event in one market | Its dates and kind |
| [`fct_campaign_enrolments`](tables/fct_campaign_enrolments.md) | Variant enrolled in a campaign | Which shops and products join, and at what price |
| [`dim_shop_promotions`](tables/dim_shop_promotions.md) | Seller's own promotion | Which promotions sellers run |
| [`fct_shop_promotion_items`](tables/fct_shop_promotion_items.md) | Variant in a seller's promotion | Its promotion price |
| [`fct_order_items`](../commercial/tables/fct_order_items.md) in commercial | Order line | What a campaign or promotion sold: `campaign_id`, `price_source` |
| [`fct_affiliate_conversions`](tables/fct_affiliate_conversions.md) | Order line bought through an affiliate | Affiliate sales and commission |
| [`dim_affiliates`](tables/dim_affiliates.md) | Affiliate, as they are now | Tier, channel, status |
| [`fct_live_sessions`](tables/fct_live_sessions.md) | Live stream | Its audience and sales |
| [`fct_coin_transactions`](tables/fct_coin_transactions.md) | Change of a user's coins | Coins earned, spent, expired and still held |
| [`fct_product_price_changes`](tables/fct_product_price_changes.md) | Change of a variant's price | How often prices change, and by how much |

## 4. Not here

In another domain:

- commercial: orders, order lines, what led to an order
- ads: paid advertising
- growth: who the buyers are, and whether they return
- finance: what the platform adds to delivery costs

Not in the data:

- Marketing outside the marketplace: search engines, social media, TV, push messages and emails
- Budgets and targets of campaigns and vouchers
- What would have sold without a voucher or campaign: sales can only be compared with other days or other orders
- Clicks on affiliate links that did not lead to an order, so no affiliate conversion rate
- Fees paid to affiliates or live hosts on top of commission
