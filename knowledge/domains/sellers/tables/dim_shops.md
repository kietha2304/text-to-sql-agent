# dim_shops

Every shop ever opened, as it is now.

## Traps

- **It has no history.** `shop_type`, `rating_average`, `follower_count` and the programme flags are today's. Grouping last year's sales by `shop_type` uses the type the shop has now, and shops get the preferred badge because they did well. Say so.
- **It includes shops that cannot sell**: closed, suspended, on holiday and waiting for verification, together about 7%. For shops open now, filter `shop_status = 'active'`. For past sales, keep them all.
- **Active is not the same as selling.** To count selling shops, count distinct `shop_id` on orders that are confirmed and not cancelled.
- **`active_products` does not look at the shop.** Suspended shops and shops on holiday still show listings as active.
- **`joined_month` goes back further than the orders.** For shops older than the order history, the first sale we see is not their first, and their early months are missing, not zero.
- Average `rating_average` over shops weighted by `rating_count`, or use `fct_product_reviews`. It is null for new shops.
- `wallet_balance` and `ad_credit_balance` are in the market's own currency. Do not add them across markets.

## Joins

`shop_id` to any shop table. `owner_user_id` to `dim_users`: some owners have two or three shops, so sellers as people are slightly fewer than shops.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per shop: a seller on the marketplace. A shop belongs to one user and sells in one market. Status, ratings, followers and balances are the values now, not a history. joined_date and joined_month are in the market's time zone.

| Column | Description |
| --- | --- |
| `shop_id` | bigint. Primary key. |
| `owner_user_id` | bigint. User who opened the shop. |
| `market_code` | varchar. Market the shop sells in. |
| `currency_code` | varchar. Currency of that market. Every amount of the shop is in it. |
| `shop_name` | varchar. Name shown to buyers. |
| `shop_type` | varchar. standard, preferred (a badge earned by good service) or mall (an official brand store). |
| `shop_status` | varchar. pending_review until verified, then active. on_holiday when the seller pauses, suspended by the platform, closed for good. |
| `is_cross_border` | boolean. True when the shop ships from another country into the market. |
| `ships_from_country` | varchar. ISO country code parcels are sent from. |
| `fulfilment_type` | varchar. seller when the shop packs and hands over its own parcels, platform when its stock sits in the marketplace's fulfilment centres. |
| `in_free_shipping_programme` | boolean. True when the shop has joined the free-shipping programme: its buyers get free-shipping vouchers and the shop pays a service fee on each order. |
| `in_cashback_programme` | boolean. True when the shop has joined the coins cashback programme, for a further service fee. |
| `rating_average` | decimal(3, 2). Average of the published ratings of the shop's products, 1 to 5. Null until the first rating. |
| `rating_count` | int. Number of published ratings behind the average. |
| `follower_count` | int. Users following the shop now. |
| `wallet_balance` | decimal(16, 2). Money in the seller's wallet now, in the market's currency: released order income not yet withdrawn. |
| `ad_credit_balance` | decimal(16, 2). Prepaid advertising credit left, in the market's currency. |
| `products` | bigint. Listings of the shop in any status, drafts and banned listings included. |
| `active_products` | bigint. Listings on sale now (status active). |
| `staff_count` | bigint. People who may work in the shop's seller centre now, the owner included. |
| `joined_at` | datetime. When the shop was opened. |
| `joined_date` | date. Calendar day the shop was opened. |
| `joined_month` | date. First day of the month the shop was opened in. |
<!-- End of columns -->
