# Ads

Advertising that sellers buy on the marketplace: what it cost, what it returned, which keywords they bid on, and the
prepaid credit it is paid from. What sellers spend is advertising revenue for the platform.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/ads.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `ad_revenue` | What sellers spent on ads in US dollars, on the day of the click. |
| `ad_sales` | Sales within 7 days of a click on an ad, in US dollars, on the day of the click. |
| `return_on_ad_spend` | Sales credited to ads divided by what sellers spent on them. |
| `ad_impressions` | Times an ad was shown. |
| `ad_clicks` | Paid clicks on ads. |
| `ad_orders` | Orders within 7 days of a click on an ad, on the day of the click, including ones cancelled later. |
| `ad_click_through_rate` | Ad clicks divided by ad impressions, as a fraction. |
| `ad_conversion_rate` | Orders credited to ads divided by ad clicks, as a fraction. |
| `cost_per_click` | Ad spend divided by ad clicks, in US dollars. |
| `advertisers` | Different shops with an ad that was shown. |
| `ad_spend_per_advertiser` | Ad spend divided by advertisers in the same period, in US dollars. |
| `advertiser_share_of_selling_shops` | Advertisers divided by selling shops in the same period, as a fraction. |
| `ad_attributed_gmv` | The part of GMV that came from ad clicks, in US dollars, on the day of the order. |
| `ad_share_of_gmv` | GMV from ads divided by all GMV, as a fraction. |
| `ad_credit_top_ups` | Ad credit that sellers bought, in US dollars. |
| `free_ad_credit` | Ad credit the platform gave to sellers, in US dollars. |
<!-- End of metrics -->

What sellers spend is `ad_revenue`. For the share of all sales, use `ad_share_of_gmv`: `ad_sales` also counts orders cancelled later.

## Start here

| Question | Use |
| --- | --- |
| Ad spend, clicks, return on ad spend, by day, market or kind of campaign | `fct_ad_daily`: [example](examples/ad_results_by_campaign_type_monthly.sql) |
| The platform's ad revenue | `fct_ad_daily`, `sum(spend_usd)` by `stat_date` |
| What share of all sales came from ads | `fct_order_items` with `is_ad_attributed`: [example](examples/ad_sales_share_of_gmv_monthly.sql) |
| Which shops advertise, and whether it pays off for them | `fct_ad_daily` by `shop_id`, with `fct_order_items`: [example](examples/advertisers_with_low_return.sql) |
| What a keyword costs and sells | `fct_ad_clicks` with `dim_ad_keywords`: [example](examples/keyword_return_on_ad_spend.sql) |
| Ads next to what buyers search for | `fct_ad_clicks` with `fct_search_keywords_daily`: [example](examples/keyword_ads_vs_searches.sql) |
| Top-ups, free credit and credit used | `fct_ad_credit_transactions`: [example](examples/ad_spend_vs_top_ups_monthly.sql) |
| How sellers set up campaigns: budget, bidding, status | `dim_ad_campaigns` |

## Tables

| Table | Use it for |
| --- | --- |
| [`fct_ad_daily`](tables/fct_ad_daily.md) | What an ad did in a day: shown, clicked, cost, sold. The first choice |
| [`fct_ad_clicks`](tables/fct_ad_clicks.md) | One paid click: who, where, which keyword, what it cost |
| [`dim_ad_campaigns`](tables/dim_ad_campaigns.md) | A seller's ad campaign as it is now |
| [`dim_ad_keywords`](tables/dim_ad_keywords.md) | A search term an ad bids on |
| [`fct_ad_credit_transactions`](tables/fct_ad_credit_transactions.md) | A change of a shop's prepaid ad credit |

## Related domains

Sales, order lines and search terms: commercial. Ad revenue next to fees: finance. Affiliates, vouchers and platform
sale events, which are also called campaigns: marketing. Shops: sellers.

## Not covered

- Advertising outside the marketplace, or the platform's own advertising
- Impressions by keyword: they are only known by ad, so there is no click-through rate for a keyword
- Bids that lost, auction prices and ad position
- Past bids, budgets and statuses: only the current ones are kept
- Whether a buyer would have bought without the ad

## Examples

- [Ad results by kind of campaign](examples/ad_results_by_campaign_type_monthly.sql)
- [Share of sales that came from ads](examples/ad_sales_share_of_gmv_monthly.sql)
- [Shops that get little back from ads](examples/advertisers_with_low_return.sql)
- [Return on ad spend by keyword](examples/keyword_return_on_ad_spend.sql)
- [Popular searches and the ads on them](examples/keyword_ads_vs_searches.sql)
- [Ad spend compared with top-ups](examples/ad_spend_vs_top_ups_monthly.sql)
