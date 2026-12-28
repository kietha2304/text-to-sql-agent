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

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per product listing, with its shop's market, its category at all three levels, its brand and the price range of its variants. A product belongs to one shop and is sold as one or more variants. Listings in every status are here: keep product_status = active for what is on sale. Prices are in the currency of the shop's market.

| Column | Description |
| --- | --- |
| `product_id` | bigint. Primary key. |
| `shop_id` | bigint. Shop that lists the product. |
| `market_code` | varchar. Market that shop sells in. |
| `category_id` | bigint. Level 3 category the product is listed in. |
| `category_name` | varchar. Name of that category. |
| `level2_category_id` | bigint. The category one level up. |
| `level2_category_name` | varchar. Name of that level 2 category. |
| `level1_category_id` | bigint. The top-level category of the product. |
| `level1_category_name` | varchar. Name of the top-level category. |
| `brand_id` | bigint. Brand of the product. Null for unbranded goods. |
| `brand_name` | varchar. Brand name as printed on the product. Null for unbranded goods. |
| `is_authorised_brand` | boolean. True when the brand owner has an official store in the mall. Listings of the brand by other shops are then checked for counterfeits. False for unbranded goods. |
| `product_title` | varchar. Listing title shown to buyers. |
| `condition` | varchar. new or used. |
| `product_status` | varchar. draft, pending_review until the platform has checked it, active when on sale, delisted by the seller, or banned by the platform. |
| `days_to_ship` | int. Days the seller has to hand an order of this product to the carrier. Later counts as a late shipment. |
| `is_pre_order` | boolean. True when the product is made or bought in after the order, with a longer days_to_ship. |
| `weight_grams` | int. Packed weight in grams, which sets the shipping fee. |
| `variant_count` | bigint. Variants of the product still offered. 0 when none is. |
| `min_price` | decimal(14, 2). Lowest current selling price among the variants still offered. Null when none is. |
| `max_price` | decimal(14, 2). Highest current selling price among the variants still offered. Null when none is. |
| `listed_at` | datetime. When the listing first went on sale. Null until it passes review. |
| `created_at` | datetime. When the listing was created. |
<!-- End of columns -->
