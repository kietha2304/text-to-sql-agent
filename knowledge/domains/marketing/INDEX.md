# Marketing

What the platform and its sellers do to sell more: vouchers, platform campaigns, sellers' own promotions, affiliates,
live streams, loyalty coins and price changes. Each table here holds one of them. Sales themselves are in commercial.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/marketing.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `voucher_cost` | What vouchers took off orders in US dollars, whoever paid. |
| `platform_voucher_cost` | The part of voucher cost the platform pays, in US dollars. |
| `shop_voucher_cost` | The part of voucher cost that shops pay for their own vouchers, in US dollars. |
| `orders_with_voucher` | Orders sold with at least one voucher, each counted once. |
| `voucher_share_of_orders` | Orders with a voucher divided by orders, as a fraction. |
| `platform_voucher_cost_rate` | Voucher cost to the platform divided by GMV, as a fraction. |
| `vouchers_claimed` | Vouchers users saved to use later, by the day they were claimed. |
| `vouchers_used` | Claimed vouchers that were used on an order, by the day they were claimed. |
| `voucher_use_rate` | Claimed vouchers used divided by vouchers claimed, as a fraction. |
| `campaign_gmv` | GMV of goods bought at a platform campaign's price, in US dollars. |
| `campaign_share_of_gmv` | Campaign GMV divided by all GMV of the period, as a fraction. |
| `campaign_offers` | Variants approved for a platform campaign, by the day they were enrolled. |
| `shops_in_campaigns` | Different shops with an approved offer in a platform campaign. |
| `average_campaign_discount` | How far campaign prices are below list prices on average, as a fraction, over approved offers. |
| `price_changes` | Times a variant's price went up or down. |
| `affiliate_sales` | Sales through affiliates' links in US dollars, by the day of the order. |
| `affiliate_orders` | Orders through affiliates' links, each counted once, rejected ones left out. |
| `affiliate_share_of_gmv` | Affiliate sales divided by GMV, as a fraction. |
| `affiliate_commission` | Commission owed or paid to affiliates in US dollars, by the day of the order. |
| `affiliate_commission_with_pending` | Commission on all affiliate sales that were not rejected, in US dollars. |
| `affiliate_commission_rate` | Commission divided by sales, as a fraction, over all affiliate sales that were not rejected. |
| `affiliate_conversions` | Order lines bought through an affiliate's link, in every status. |
| `rejected_affiliate_conversions` | Affiliate conversions that earn nothing, because the order was never paid, cancelled or returned. |
| `affiliate_rejection_rate` | Rejected conversions divided by all, as a fraction. |
| `selling_affiliates` | Different affiliates with a sale that was not rejected. |
| `live_sessions` | Live streams held by shops. |
| `live_sessions_with_sale` | Live streams that sold something. |
| `live_session_success_rate` | Live sessions with a sale divided by all, as a fraction. |
| `live_sales` | Sales from live streams in US dollars, on the day of the stream. |
| `live_orders` | Orders from live streams, on the day of the stream. |
| `live_views` | Viewers of each live stream, added up. |
| `live_orders_per_view` | Live orders divided by viewers, as a fraction. |
| `coins_earned` | Coins given for completed orders, reviews and check-ins. |
| `coins_spent` | Coins spent at checkout, less those given back on cancelled orders. |
| `coins_expired` | Coins that ran out before they were spent. |
| `coins_outstanding` | Coins users still held at the end of each day, or at the end of the period with another grain. |
<!-- End of metrics -->

## Start here

| Question | Use |
| --- | --- |
| What vouchers cost, who pays, how many orders use one | `fct_voucher_uses`: [example](examples/voucher_cost_by_payer_monthly.sql) |
| How many vouchers are claimed and used | `dim_vouchers`: [example](examples/voucher_claims_and_uses.sql) |
| What a platform campaign sold | `fct_order_items` by `campaign_id`, with `dim_platform_campaigns`: [example](examples/campaign_results.sql) |
| Whether a campaign lifted sales | `fct_orders` with `dim_platform_campaigns`: [example](examples/campaign_uplift_by_type.sql) |
| Which shops and products join a campaign | `fct_campaign_enrolments` |
| What sells at promotion prices, and the discount sellers give | `fct_order_items` by `price_source`: [example](examples/sales_by_price_type_monthly.sql) |
| Which promotions sellers run | `dim_shop_promotions`, `fct_shop_promotion_items` for the variants |
| Affiliate sales, commission and rankings | `fct_affiliate_conversions`: [by status](examples/affiliate_commission_by_status_monthly.sql), [ranking](examples/top_affiliates_90_days.sql) |
| Live-stream audience and sales | `fct_live_sessions` |
| Coins earned, spent, expired and still held | `fct_coin_transactions`: [example](examples/coin_liability_monthly.sql) |
| How often sellers change prices, and by how much | `fct_product_price_changes` |

## Tables

| Table | Use it for |
| --- | --- |
| [`fct_voucher_uses`](tables/fct_voucher_uses.md) | A voucher used on an order, and what it took off |
| [`fct_voucher_claims`](tables/fct_voucher_claims.md) | A voucher saved by a user, used or not |
| [`dim_vouchers`](tables/dim_vouchers.md) | A voucher: issuer, terms, claimed and used so far |
| [`dim_platform_campaigns`](tables/dim_platform_campaigns.md) | A platform sale event in one market |
| [`fct_campaign_enrolments`](tables/fct_campaign_enrolments.md) | A variant enrolled in a campaign, with its price |
| [`dim_shop_promotions`](tables/dim_shop_promotions.md) | A seller's own promotion |
| [`fct_shop_promotion_items`](tables/fct_shop_promotion_items.md) | A variant in a seller's promotion |
| [`fct_affiliate_conversions`](tables/fct_affiliate_conversions.md) | An order line bought through an affiliate, with its commission |
| [`dim_affiliates`](tables/dim_affiliates.md) | An affiliate: tier, channel, status |
| [`fct_live_sessions`](tables/fct_live_sessions.md) | A live stream, its audience and its sales |
| [`fct_coin_transactions`](tables/fct_coin_transactions.md) | A change of a user's coins |
| [`fct_product_price_changes`](tables/fct_product_price_changes.md) | A change of a variant's price |

## Related domains

Orders, order lines and what led to an order: commercial. Paid advertising: ads. Who the buyers are and whether they
return: growth. What the platform adds to delivery costs: finance.

## Not covered

- Marketing outside the marketplace: search engines, social media, TV, push messages and emails
- Budgets and targets of campaigns and vouchers
- What would have sold without a voucher or campaign. Sales can only be compared with other days or other orders
- Clicks on affiliate links that did not lead to an order, so no affiliate conversion rate
- Fees paid to affiliates or live hosts on top of commission

## Examples

- [What vouchers cost and who pays](examples/voucher_cost_by_payer_monthly.sql)
- [Vouchers issued, claimed and used](examples/voucher_claims_and_uses.sql)
- [What each platform campaign sold](examples/campaign_results.sql)
- [Campaign days compared with normal days](examples/campaign_uplift_by_type.sql)
- [Sales at regular, campaign and promotion prices](examples/sales_by_price_type_monthly.sql)
- [Affiliate sales and commission by status](examples/affiliate_commission_by_status_monthly.sql)
- [Best affiliates in each market](examples/top_affiliates_90_days.sql)
- [Coins held, spent and expired](examples/coin_liability_monthly.sql)
