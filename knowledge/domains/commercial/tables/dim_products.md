# dim_products

One row per listing, as it is now.

## Traps

- **It holds every status**, drafts and banned listings included. About one in ten is not on sale. Filter `product_status = 'active'` for what can be bought.
- **It has no history.** It cannot say how many products were active last month. For status changes see `fct_listing_status_changes`.
- `min_price` and `max_price` are in the market's currency, so do not compare them across markets.
- `brand_id` is null for unbranded goods, which are about half of all listings.
- The same item sold by two shops is two products. There is no common item code.

## Joins

`shop_id` to `dim_shops`, `category_id` to `dim_categories`, `brand_id` to `dim_brands`. The category and brand names are already here.
