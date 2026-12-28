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
