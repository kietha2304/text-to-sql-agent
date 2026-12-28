# fct_inventory_levels

Stock at this moment. There is no history here.

## Traps

- **It includes stock that cannot be bought.** Around 15% of variants are switched off or belong to a product that is not on sale. For stock health, join and keep `dim_variants.is_active` and `dim_products.product_status = 'active'`.
- **A variant can be held in several places.** Add up `quantity_on_hand` and `reorder_point` per variant before calling it low or out of stock. `stock_status` is per place. So far each variant is in one place only.
- **Almost nothing is out of stock**, and low stock is about 2% of variants. A rate of zero is right, not a mistake.
- **`reorder_point` is only two or so units, whatever the sales.** For what will run out, compare stock with the units sold in the last 30 days.
- **`stock_value_at_price` is in the market's currency** and there is no currency column. Multiply by `latest_usd_rate` in `dim_markets`, through the product's `market_code`.

## Joins

`variant_id` to `dim_variants`, `product_id` to `dim_products` (market and category), `fulfilment_centre_id` to `dim_fulfilment_centres`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per variant and place: the stock on hand now, in the seller's own stock or in a fulfilment centre. A variant kept in several places has several rows: add them up for the variant's stock. This is the position now, not a history: the changes are in fct_inventory_movements.

| Column | Description |
| --- | --- |
| `inventory_level_id` | bigint. Primary key. |
| `variant_id` | bigint. Variant the stock is of. |
| `product_id` | bigint. Product the variant belongs to. Null while the variant is missing from dim_variants. |
| `shop_id` | bigint. Shop that lists the product. Null while the variant is missing from dim_variants. |
| `fulfilment_centre_id` | bigint. Fulfilment centre holding the stock. Null when the seller holds it. |
| `held_by` | varchar. seller when the seller holds the stock, fulfilment_centre when the marketplace does. |
| `quantity_on_hand` | int. Units available to sell now. |
| `reorder_point` | int. Level at or below which the seller centre warns that stock is running low. |
| `stock_status` | varchar. out_of_stock when no unit is left, low_stock when the quantity is at or below the reorder point, in_stock otherwise. |
| `stock_value_at_price` | decimal(25, 2). Units on hand times the variant's current selling price, in the currency of the shop's market. A sales value, not a cost: the platform does not know what the goods cost the seller. Null while the variant is missing from dim_variants. |
| `updated_at` | datetime. When the level last changed. |
<!-- End of columns -->
