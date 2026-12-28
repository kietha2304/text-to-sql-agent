# fct_product_price_changes

The history of sellers' price settings. It is not a record of the prices buyers paid.

## Traps

- **Leave out `direction = 'initial'`**: those are new variants, and make up nine in ten rows. For price rises and cuts, keep `increase` and `decrease`.
- **Campaign and promotion prices are mostly not here.** Only a handful of the thousands of variants in an 11.11 sale have a row with reason `campaign` around that day. For the discount in a campaign, use `fct_campaign_enrolments` or `seller_discount_amount` on `fct_order_items`: about 38% off list price, while the cuts here average about 10%.
- **`price_change_percent` is a percentage, not a fraction**: 10 means 10%. Average rises and cuts separately, because together they cancel out.
- Never average `price_change` or `new_price` across markets: they are in local currency.
- History other than first prices covers about one year.

## Joins

`variant_id` to `dim_variants`, `product_id` to `dim_products`, `shop_id` to `dim_shops`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row for every change of a variant's selling price, with its product, shop and market. The first price of a variant is a row too, with direction initial. Rows are only ever added. Prices are in the market's currency. change_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `price_change_id` | bigint. Primary key. |
| `variant_id` | bigint. Variant whose price changed. |
| `product_id` | bigint. Product the variant belongs to. |
| `shop_id` | bigint. Shop that lists the product. |
| `market_code` | varchar. Market that shop sells in. |
| `currency_code` | varchar. Currency of the prices. |
| `change_reason` | varchar. initial, seller_update, shop_promotion or campaign. |
| `old_price` | decimal(14, 2). Price before. Null for the first price. |
| `new_price` | decimal(14, 2). Price after. |
| `price_change` | decimal(15, 2). new_price minus old_price: negative for a cut. Null for the first price. |
| `price_change_percent` | decimal(22, 2). The change as a percentage of the old price, to two decimals (-10.00 = a cut of 10%). Null for the first price. |
| `direction` | varchar. initial for the first price, increase, decrease, or unchanged when the price was set to the same value. |
| `change_date` | date. Calendar day the price changed. |
| `changed_at` | datetime. When the price changed. |
<!-- End of columns -->
