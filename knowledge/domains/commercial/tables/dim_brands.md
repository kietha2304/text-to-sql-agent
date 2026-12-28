# dim_brands

One row per brand.

## Traps

- `products`, `active_products` and `shops` count listings now, not sales. For sales group `fct_order_items` by brand.
- Unbranded goods have no row here, and they are nearly half of GMV. Say "of branded sales" when a share leaves them out.
- `is_authorised_brand` describes the brand, not the shop. Ordinary shops sell authorised brands too.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per brand that products can be listed under, with how widely it is carried.

| Column | Description |
| --- | --- |
| `brand_id` | bigint. Primary key. |
| `brand_name` | varchar. Brand name as printed on the product. |
| `is_authorised` | boolean. True when the brand owner has an official store in the mall. Listings of the brand by other shops are then checked for counterfeits. |
| `is_active` | boolean. False once the brand can no longer be chosen for a listing. |
| `products` | bigint. Listings of the brand in any status, over all markets. 0 when none. |
| `active_products` | bigint. Of those, listings on sale now. |
| `shops` | bigint. Different shops with at least one listing of the brand on sale now. |
<!-- End of columns -->
