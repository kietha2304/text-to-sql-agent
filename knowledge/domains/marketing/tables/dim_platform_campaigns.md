# dim_platform_campaigns

One row per campaign and market: 11.11 is one row in each market. Sales are not here.

## Traps

- **`end_date` is not a campaign day.** Campaigns close at midnight as it begins. Use `order_date >= start_date AND order_date < end_date`, or `ordered_at` with `starts_at` and `ends_at`. With `<=`, an 11.11 sale gets a second, normal day.
- **Three measures of a campaign's sales, all different:**
  - Sold in the campaign: `fct_order_items` with that `campaign_id`. This is the default.
  - Sold in the market while it ran: `fct_orders` by market and `ordered_at`. Campaign prices are about three quarters of this on double days and about half in other campaigns.
  - Orders that a campaign led to: `order_source = 'campaign'` on `fct_orders`. About a quarter of their value is lines at other prices, so do not use it for campaign sales.
- **Payday campaigns run up to three days, the others one.** Compare sales per day, not per campaign.
- **Upcoming campaigns are included** and have no sales yet. Keep `end_date <= max(order_date)` from `fct_orders` for results.
- A `payday` campaign is not the same as `is_payday_period` in `dim_dates`, which covers more days.

## Joins

`campaign_id` to `fct_order_items` and `fct_campaign_enrolments`. Filter lines on `is_confirmed AND NOT is_cancelled`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per sales event run by the marketplace in a market, such as 9.9, 11.11 and payday sales, with how many shops and variants are enrolled in it. start_date and end_date are in the market's time zone.

| Column | Description |
| --- | --- |
| `campaign_id` | bigint. Primary key. |
| `market_code` | varchar. Market the campaign runs in. |
| `campaign_name` | varchar. Name shown to buyers, for example 11.11 Big Sale. |
| `campaign_type` | varchar. double_day (9.9, 11.11 and the like), payday, brand_day or flash_sale. |
| `starts_at` | datetime. When the campaign opens. |
| `ends_at` | datetime. When the campaign closes. |
| `start_date` | date. Calendar day the campaign opens. |
| `end_date` | date. Calendar day the campaign closes. |
| `enrolled_variants` | bigint. Variants shops have enrolled in the campaign and the platform has approved. 0 when none. |
| `enrolled_shops` | bigint. Different shops with at least one approved variant in the campaign. 0 when none. |
<!-- End of columns -->
