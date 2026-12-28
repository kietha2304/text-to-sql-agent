# dim_variants

One row per version of a product, with its price now.

## Traps

- **Inactive variants are included.** Filter `is_active`, and also `product_status = 'active'` on `dim_products`.
- Prices are current and in the market's currency. For the price a buyer paid use `unit_price` on `fct_order_items`; for past prices use `fct_product_price_changes`.
- Stock is not here. It is in `fct_inventory_levels`.
