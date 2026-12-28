# fct_carts

Carts of about the last month only.

## Traps

- **Old carts are removed** about 30 days after their last change. There is no monthly trend, and the oldest days hold only what is left: at first checked-out carts and no abandoned ones. Start two days after the oldest abandoned cart.
- **Recent carts cannot be abandoned yet.** It takes a week without activity, so the newest week shows an abandonment rate near zero. Leave out the newest ten days. With all days in, the rate comes out near 30% instead of about 40%.
- **Not every purchase comes from a cart.** There are about 40% more checkouts than checked-out carts, so do not divide orders by carts.
- `cart_value` is in the market's own currency. For US dollars, join `dim_exchange_rates` on `currency_code` and `date_day = cart_date`.
- It holds totals only, not which products were left behind. Add to carts per product are in `fct_product_daily`.

## Joins

`user_id` to `dim_users`. There is no link from a cart to its order or checkout.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per shopping cart, with what is in it now. A cart is checked out, or abandoned after a week without activity. Items the user took out again are not counted. Carts arrive within minutes and users hourly, so the cart of a brand-new user has no market or currency until the next load of users. cart_date is in the time zone of the user's market, or the UTC day while the user is missing.

| Column | Description |
| --- | --- |
| `cart_id` | bigint. Primary key. |
| `user_id` | bigint. User the cart belongs to. |
| `market_code` | varchar. Market of the user's account. Null while the user is missing from the users table. |
| `currency_code` | varchar. Currency of that market, which cart_value is in. Null while the user is missing from the users table. |
| `platform` | varchar. Where the cart was filled: android, ios or web. |
| `cart_status` | varchar. active, checked_out or abandoned. |
| `is_checked_out` | boolean. True when the cart was checked out. |
| `is_abandoned` | boolean. True when the cart was abandoned: a week passed without activity. |
| `items` | bigint. Lines in the cart now, one per variant added. 0 for an empty cart. |
| `units` | bigint. Units wanted, summed over those lines. 0 for an empty cart. |
| `cart_value` | decimal(35, 2). Units times the price each item had when it was added, summed over the cart. 0 for an empty cart. |
| `cart_date` | date. Calendar day the first item was added. |
| `created_at` | datetime. When the first item was added. |
| `updated_at` | datetime. When the cart last changed. |
<!-- End of columns -->
