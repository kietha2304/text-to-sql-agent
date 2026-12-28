# dim_brands

One row per brand.

## Traps

- `products`, `active_products` and `shops` count listings now, not sales. For sales group `fct_order_items` by brand.
- Unbranded goods have no row here, and they are nearly half of GMV. Say "of branded sales" when a share leaves them out.
- `is_authorised_brand` describes the brand, not the shop. Ordinary shops sell authorised brands too.
