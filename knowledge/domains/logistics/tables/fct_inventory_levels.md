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
