# fct_campaign_enrolments

What sellers offered in a campaign, not what sold.

## Traps

- **Keep `is_approved`** for offers that buyers could see. Only approved variants have sales.
- **It has no sales.** For those, use `fct_order_items` with the same `campaign_id` and `variant_id`.
- Campaigns that have not started still gain enrolments, so their counts look small next to past ones.
- `campaign_price` is in the market's currency. Compare markets with `discount_rate`.

## Joins

`campaign_id` to `dim_platform_campaigns`, `variant_id` to `dim_variants`. To `fct_order_items`, join on both `campaign_id` and `variant_id`: a variant is in many campaigns.
