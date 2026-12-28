# fct_shop_promotion_items

What sellers put on promotion, not what sold.

## Traps

- **An order line does not name its promotion.** To credit sales to one, match `variant_id` and the order date to `start_date` and `end_date`, and keep `price_source = 'shop_promotion'`. Without that filter, lines sold at campaign prices are counted too: a platform campaign price wins over the promotion price.
- **Average `discount_rate` here is what was offered.** What sellers really gave up is `sum(seller_discount_amount * usd_rate) / sum((line_amount + seller_discount_amount) * usd_rate)` on `fct_order_items`.
- `promotion_price` is in the market's currency.

## Joins

`shop_promotion_id` to `dim_shop_promotions`, `variant_id` to `dim_variants`. A variant can be in several promotions over time.
