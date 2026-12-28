# fct_order_items

One row per order line. Use it for sales by product, category, brand, campaign, ad or live session.

## Traps

- **It holds the lines of every order.** For sales, filter `is_confirmed AND NOT is_cancelled`.
- **Count orders with `count(DISTINCT order_id)`**, not `count(*)`.
- `line_amount` is after the seller's price discount, but before vouchers and coins. Those are on the order and are not split over the lines.
- `is_ad_attributed` and `order_source = 'ads'` are different: the first is about the line, the second about the whole order. They do not give the same sales.
- Categories are the product's current ones, not those at the time of the order.
- **Do not use the sales filter for return rates.** A fully returned order ends as cancelled, so the rate comes out at a fraction of the real one. See the logistics example on return rate by category.
- `returned_quantity` counts refunded units only. Open and rejected requests are in `fct_returns`.

## Joins

`order_id` to `fct_orders`, `product_id` to `dim_products`, `variant_id` to `dim_variants`, `category_id` to `dim_categories`. The order's date, market, buyer and status are already here.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per order line: one variant, its quantity and the price it sold at, with the date, status and buyer of its order. Lines of every order are here, unpaid and cancelled orders included: for sales keep is_confirmed and leave out is_cancelled. Amounts are in the market's currency unless the name ends in _usd. order_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `order_item_id` | bigint. Primary key. |
| `order_id` | bigint. Order the line belongs to. |
| `user_id` | bigint. The buyer. |
| `shop_id` | bigint. The shop that sold it. |
| `market_code` | varchar. Market the order was placed in. |
| `currency_code` | varchar. Currency of the amounts. |
| `product_id` | bigint. Product sold. |
| `variant_id` | bigint. Variant sold. |
| `category_id` | bigint. Level 3 category the product is listed in now. Null while the product is missing from dim_products. |
| `level1_category_id` | bigint. Top-level category of the product. Null while the product is missing from dim_products. |
| `order_date` | date. Calendar day the buyer placed the order. |
| `ordered_at` | datetime. When the buyer placed the order. |
| `order_status` | varchar. Status of the order now: unpaid, to_ship, shipped, delivered, completed or cancelled. |
| `is_confirmed` | boolean. False while the order is unpaid, and for an order cancelled because the buyer never paid. True for every other order, including those cancelled later. |
| `is_cancelled` | boolean. True when the order is cancelled. |
| `is_completed` | boolean. True once the order completed and its money was released to the seller. |
| `order_source` | varchar. What led to the order: organic browsing, search, ads, affiliate, live or campaign. |
| `quantity` | int. Units sold. |
| `original_price` | decimal(14, 2). List price of one unit when the order was placed. |
| `unit_price` | decimal(14, 2). Price one unit actually sold at, after the seller's own price discount. |
| `line_amount` | decimal(25, 2). Value of the line: unit_price times quantity. The lines of an order add up to its items_amount. |
| `seller_discount_amount` | decimal(26, 2). What the seller's own price discount took off the line: original_price minus unit_price, times quantity. 0 for a line sold at list price. |
| `price_source` | varchar. Where unit_price came from: regular, shop_promotion or campaign. |
| `campaign_id` | bigint. Platform campaign the line was bought in. Null otherwise. |
| `ad_click_id` | bigint. Ad click the line is credited to: the buyer's last click on an ad for the product in the 7 days before. Null otherwise. |
| `is_ad_attributed` | boolean. True when the line is credited to an ad click. |
| `live_session_id` | bigint. Live session the line was bought from. Null otherwise. |
| `returned_quantity` | bigint. Units of the line covered by return requests that ended in a refund, whether the goods were sent back or the buyer kept them. 0 when there is none. |
| `usd_rate` | decimal(18, 10). US dollars for one unit of the order's currency on order_date. Use it to convert any amount on the line. |
| `line_amount_usd` | decimal(35, 2). line_amount in US dollars, at the exchange rate of order_date. |
<!-- End of columns -->
