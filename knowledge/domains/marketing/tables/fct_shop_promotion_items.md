# fct_shop_promotion_items

What sellers put on promotion, not what sold.

## Traps

- **An order line does not name its promotion.** To credit sales to one, match `variant_id` and the order date to `start_date` and `end_date`, and keep `price_source = 'shop_promotion'`. Without that filter, lines sold at campaign prices are counted too: a platform campaign price wins over the promotion price.
- **Average `discount_rate` here is what was offered.** What sellers really gave up is `sum(seller_discount_amount * usd_rate) / sum((line_amount + seller_discount_amount) * usd_rate)` on `fct_order_items`.
- `promotion_price` is in the market's currency.

## Joins

`shop_promotion_id` to `dim_shop_promotions`, `variant_id` to `dim_variants`. A variant can be in several promotions over time.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per variant in a shop promotion, with the price it sells at while the promotion runs and the discount that price gives. Prices are in the market's currency. start_date and end_date are in the market's time zone.

| Column | Description |
| --- | --- |
| `shop_promotion_item_id` | bigint. Primary key. |
| `shop_promotion_id` | bigint. Promotion the variant is in. |
| `shop_id` | bigint. Shop running the promotion. |
| `market_code` | varchar. Market that shop sells in. |
| `promotion_type` | varchar. discount (a lower price for a while), bundle_deal (buy several for less) or add_on_deal (a cheaper extra with a main item). |
| `promotion_status` | varchar. upcoming, ongoing, ended or cancelled by the seller. |
| `variant_id` | bigint. Variant on promotion. |
| `product_id` | bigint. Product the variant belongs to. |
| `promotion_price` | decimal(14, 2). Price of the variant during the promotion. |
| `list_price` | decimal(14, 2). The variant's list price now, before any discount. |
| `discount_rate` | decimal(20, 4). Share of the list price the promotion price takes off: 1 minus promotion_price over list_price, as a fraction (0.25 = 25%). |
| `purchase_limit` | int. Most units one buyer may take at the promotion price. Null for no limit. |
| `start_date` | date. Calendar day the promotion starts. |
| `end_date` | date. Calendar day the promotion ends. |
| `added_at` | datetime. When the variant was added to the promotion. |
<!-- End of columns -->
