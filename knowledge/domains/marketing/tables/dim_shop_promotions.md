# dim_shop_promotions

Promotions sellers run and pay for themselves. Platform events are in `dim_platform_campaigns`.

## Traps

- **Only `discount` promotions exist in the data so far.** There are no bundle or add-on deals, so do not compare types without checking.
- **Sales are not here, and order lines do not name the promotion.** For sales at promotion prices, use `fct_order_items` with `price_source = 'shop_promotion'`. They are under 1% of sales in most months.
- A few promotions have no variants. Leave them out when counting active promotions.
- `price_source = 'regular'` does not mean full price: those lines still sell at about 15% below list price on average.

## Joins

`shop_promotion_id` to `fct_shop_promotion_items`, `shop_id` to `dim_shops`.
