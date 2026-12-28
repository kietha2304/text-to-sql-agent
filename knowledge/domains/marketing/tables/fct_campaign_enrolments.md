# fct_campaign_enrolments

What sellers offered in a campaign, not what sold.

## Traps

- **Keep `is_approved`** for offers that buyers could see. Only approved variants have sales.
- **It has no sales.** For those, use `fct_order_items` with the same `campaign_id` and `variant_id`.
- Campaigns that have not started still gain enrolments, so their counts look small next to past ones.
- `campaign_price` is in the market's currency. Compare markets with `discount_rate`.

## Joins

`campaign_id` to `dim_platform_campaigns`, `variant_id` to `dim_variants`. To `fct_order_items`, join on both `campaign_id` and `variant_id`: a variant is in many campaigns.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per variant a shop has enrolled in a platform campaign, with the price and stock it commits and the discount that price gives. Enrolments in every status are here: keep is_approved for offers buyers can see. Prices are in the market's currency. enrolment_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `campaign_product_id` | bigint. Primary key. |
| `campaign_id` | bigint. Campaign the variant is enrolled in. |
| `market_code` | varchar. Market the campaign runs in. |
| `campaign_type` | varchar. double_day (9.9, 11.11 and the like), payday, brand_day or flash_sale. |
| `variant_id` | bigint. Variant enrolled. |
| `product_id` | bigint. Product the variant belongs to. |
| `shop_id` | bigint. Shop that lists the product. |
| `campaign_product_status` | varchar. pending until the platform has checked the offer, then approved or rejected. |
| `is_approved` | boolean. True when the platform approved the offer. |
| `campaign_price` | decimal(14, 2). Price the variant sells at while the campaign runs. |
| `list_price` | decimal(14, 2). The variant's list price now, before any discount. |
| `discount_rate` | decimal(20, 4). Share of the list price the campaign price takes off: 1 minus campaign_price over list_price, as a fraction (0.25 = 25%). |
| `campaign_stock` | int. Units the seller has set aside for the campaign. |
| `enrolment_date` | date. Calendar day the seller enrolled the variant. |
| `enrolled_at` | datetime. When the seller enrolled the variant. |
<!-- End of columns -->
