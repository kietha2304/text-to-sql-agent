# dim_ad_campaigns

A seller's ad campaign as it is now. Platform sale events such as 11.11 are in `dim_platform_campaigns`.

## Traps

- **Status is today's.** Campaigns now paused or ended did spend earlier. For campaigns that ran in a period, take `ad_campaign_id` from `fct_ad_daily`.
- **`daily_budget` is null when there is no limit**, for nearly a third of campaigns. Do not read null as zero, and do not add budgets up as if they were the total. It is in the market's currency.
- Most advertisers run several kinds of campaign, so shops by `campaign_type` add up to more than all advertisers.
- `active_ads` is 0 for paused and ended campaigns. `ads` counts all of them.

## Joins

`ad_campaign_id` to `fct_ad_daily`, `fct_ad_clicks` and `dim_ad_keywords`, `shop_id` to `dim_shops`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per advertising campaign a seller runs on the marketplace, paid per click from prepaid ad credit, with the shop's market and the number of ads in it. One ad is one product in one campaign.

| Column | Description |
| --- | --- |
| `ad_campaign_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop that runs and pays for the campaign. |
| `market_code` | varchar. Market that shop sells in. |
| `ad_campaign_name` | varchar. Name the seller gave the campaign. |
| `campaign_type` | varchar. search (shown for keywords buyers search), discovery (shown on browsing pages and next to similar products) or shop (promotes the shop itself). |
| `bidding_strategy` | varchar. manual when the seller sets each bid, auto when the platform bids within the budget. |
| `daily_budget` | decimal(14, 2). Most the campaign may spend in a day, in the market's currency. Null for no limit. |
| `ad_campaign_status` | varchar. scheduled, ongoing, paused by the seller or for lack of credit, or ended. |
| `starts_at` | datetime. When the campaign starts. |
| `ends_at` | datetime. When the campaign ends. Null when it runs until stopped. |
| `ads` | bigint. Products promoted in the campaign, whatever the status of the ad. 0 when none. |
| `active_ads` | bigint. Of those, ads that are active (not paused or ended). |
<!-- End of columns -->
