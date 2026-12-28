# dim_shop_promotions

Promotions sellers run and pay for themselves. Platform events are in `dim_platform_campaigns`.

## Traps

- **Only `discount` promotions exist in the data so far.** There are no bundle or add-on deals, so do not compare types without checking.
- **Sales are not here, and order lines do not name the promotion.** For sales at promotion prices, use `fct_order_items` with `price_source = 'shop_promotion'`. They are under 1% of sales in most months.
- A few promotions have no variants. Leave them out when counting active promotions.
- `price_source = 'regular'` does not mean full price: those lines still sell at about 15% below list price on average.

## Joins

`shop_promotion_id` to `fct_shop_promotion_items`, `shop_id` to `dim_shops`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per promotion a seller runs in their own shop and pays for: a price discount, a bundle deal or an add-on deal. start_date and end_date are in the market's time zone.

| Column | Description |
| --- | --- |
| `shop_promotion_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop running the promotion. |
| `market_code` | varchar. Market that shop sells in. |
| `promotion_name` | varchar. Name the seller gave the promotion. |
| `promotion_type` | varchar. discount (a lower price for a while), bundle_deal (buy several for less) or add_on_deal (a cheaper extra with a main item). |
| `promotion_status` | varchar. upcoming, ongoing, ended or cancelled by the seller. |
| `starts_at` | datetime. When the promotion starts. |
| `ends_at` | datetime. When the promotion ends. |
| `start_date` | date. Calendar day the promotion starts. |
| `end_date` | date. Calendar day the promotion ends. |
| `duration_days` | double. Days from start to end, to one decimal. |
| `variants` | bigint. Variants in the promotion. 0 when none has been added. |
<!-- End of columns -->
