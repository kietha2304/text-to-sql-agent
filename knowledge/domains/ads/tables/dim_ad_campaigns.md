# dim_ad_campaigns

A seller's ad campaign as it is now. Platform sale events such as 11.11 are in `dim_platform_campaigns`.

## Traps

- **Status is today's.** Campaigns now paused or ended did spend earlier. For campaigns that ran in a period, take `ad_campaign_id` from `fct_ad_daily`.
- **`daily_budget` is null when there is no limit**, for nearly a third of campaigns. Do not read null as zero, and do not add budgets up as if they were the total. It is in the market's currency.
- Most advertisers run several kinds of campaign, so shops by `campaign_type` add up to more than all advertisers.
- `active_ads` is 0 for paused and ended campaigns. `ads` counts all of them.

## Joins

`ad_campaign_id` to `fct_ad_daily`, `fct_ad_clicks` and `dim_ad_keywords`, `shop_id` to `dim_shops`.
