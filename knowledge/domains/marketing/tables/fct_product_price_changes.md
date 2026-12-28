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
