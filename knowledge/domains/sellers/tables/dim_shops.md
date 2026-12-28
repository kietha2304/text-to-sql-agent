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
