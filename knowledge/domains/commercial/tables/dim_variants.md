# dim_variants

One row per version of a product, with its price now.

## Traps

- **Inactive variants are included.** Filter `is_active`, and also `product_status = 'active'` on `dim_products`.
- Prices are current and in the market's currency. For the price a buyer paid use `unit_price` on `fct_order_items`; for past prices use `fct_product_price_changes`.
- Stock is not here. It is in `fct_inventory_levels`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per product variant: a version of a product a buyer chooses, such as a colour and size. Price and stock are kept per variant, and a product with no options has one variant. Prices are the current ones, in the currency of the shop's market.

| Column | Description |
| --- | --- |
| `variant_id` | bigint. Primary key. |
| `product_id` | bigint. Product the variant belongs to. |
| `shop_id` | bigint. Shop that lists the product. |
| `sku` | varchar. The seller's stock keeping unit code. Unique. |
| `variant_name` | varchar. The options that make the variant, for example Black / M. Default for a product with no options. |
| `original_price` | decimal(14, 2). List price before any discount, shown struck through. |
| `price` | decimal(14, 2). Price the variant sells at now. The platform does not know what the goods cost the seller. |
| `discount_rate` | decimal(20, 4). Share of the list price taken off now: 1 minus price over original_price, as a fraction (0.25 = 25%). 0 when the variant sells at its list price. |
| `is_active` | boolean. False once the variant is no longer offered. |
| `created_at` | datetime. When the variant was created. |
<!-- End of columns -->
