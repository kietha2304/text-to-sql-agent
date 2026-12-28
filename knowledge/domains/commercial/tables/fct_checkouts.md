# fct_checkouts

One row per checkout: one payment by one buyer, for one or more shops.

## Traps

- **`total_amount` is what the buyer pays, not GMV**: vouchers and coins are taken off and shipping is added.
- There is no confirmed or cancelled flag here. For sales use `fct_orders`.
- **`is_paid` is false for cash on delivery until the courier collects the money**, so many unpaid COD checkouts are parcels on their way or cancelled orders, not buyers who dropped out. Judge payment success on prepaid methods only.
- `payment_method_type` is the method chosen at checkout.

## Joins

`checkout_id` to `fct_orders` and `fct_payments`. Both have several rows per checkout, so do not add up `total_amount` after joining.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per checkout: what a buyer pays for in one go. A checkout with items from several shops becomes one order per shop. Checkouts that were never paid are included. Amounts are in the market's currency unless the name ends in _usd. checkout_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `checkout_id` | bigint. Primary key. |
| `user_id` | bigint. The buyer. |
| `cart_id` | bigint. Cart that was checked out. Null for a buy-now purchase. |
| `market_code` | varchar. Market the purchase was made in. |
| `currency_code` | varchar. Currency of the amounts. |
| `platform` | varchar. Where the buyer checked out: android, ios or web. |
| `payment_method_id` | bigint. How the buyer chose to pay. |
| `payment_method_type` | varchar. Kind of that payment method: cod (cash on delivery), e_wallet, card, bank_transfer or pay_later. |
| `order_count` | int. Number of orders the checkout was split into, one per shop. |
| `total_amount` | decimal(16, 2). What the buyer owes for all its orders together. Equals the sum of their total_amount. |
| `total_amount_usd` | decimal(26, 2). total_amount in US dollars, at the exchange rate of checkout_date. |
| `checkout_date` | date. Calendar day the buyer placed the checkout. |
| `checked_out_at` | datetime. When the buyer placed the checkout. |
| `payment_attempts` | bigint. Payment attempts made for the checkout, in any status. With cash on delivery each order is paid on its own, so there can be one per order. 0 when none yet. |
| `failed_payment_attempts` | bigint. Of those, attempts that failed. Expired attempts are not counted. |
| `is_paid` | boolean. True once at least one payment for the checkout has succeeded. With cash on delivery that is as soon as the first of its orders is paid to the courier. |
| `first_paid_at` | datetime. When the first successful payment was made. Null until then. |
<!-- End of columns -->
