# fct_payments

For why and when payments fail. For how buyers pay, `fct_checkouts` is easier: one row per purchase, with its attempts counted.

## Traps

- **Rows are attempts, not purchases.** A buyer who fails and tries again has several. For money received, filter `is_successful`.
- **Cash on delivery has one payment per order, prepaid one per checkout.** Counting successful payments therefore overstates cash on delivery. Compare methods by checkouts or by orders.
- **Cash on delivery never fails here.** Its row appears only when the courier collects the cash, on average six days after the order. Refused parcels leave no payment: see `is_delivery_failed` in `fct_shipments`. Leave `cod` out of failure rates, or they look too low.
- **The amount of failed attempts is not lost sales.** Nearly nine in ten prepaid checkouts with a failure are paid in the end, and each retry repeats the amount. Lost sales are checkouts with `is_paid` false.
- **Failure rate is failed attempts divided by all attempts with that method**, in any status. `expired` means the buyer never paid and is not a failure: report it separately.
- **Payments received are not GMV**: they are after vouchers and coins, include shipping, and later refunds are not taken off.

## Joins

`checkout_id` to `fct_checkouts`. Do not join prepaid payments to `fct_orders` on `checkout_id` and add up `amount`: a checkout with
several orders repeats it (over 60% too high when tried). `order_id` works only for cash on delivery. `payment_method_id` to `dim_payment_methods`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per payment attempt. A prepaid checkout is paid once for all its orders, possibly after failed attempts. With cash on delivery each order is paid on its own, to the courier. payment_date is the day of the attempt, in the market's time zone.

| Column | Description |
| --- | --- |
| `payment_id` | bigint. Primary key. |
| `checkout_id` | bigint. Checkout the payment is for. |
| `order_id` | bigint. Order the payment is for, when it is cash on delivery. Null for a prepaid payment, which covers the whole checkout. |
| `user_id` | bigint. The buyer, from the checkout. |
| `market_code` | varchar. Market the purchase was made in. |
| `currency_code` | varchar. Currency of the amount. |
| `payment_method_id` | bigint. How the buyer paid. |
| `payment_method_type` | varchar. Kind of that payment method: cod (cash on delivery), e_wallet, card, bank_transfer or pay_later. |
| `payment_status` | varchar. pending, succeeded, failed, or expired when the buyer never paid. |
| `is_successful` | boolean. True when the attempt succeeded. |
| `failure_reason` | varchar. Why the attempt failed, for example insufficient_funds or bank_declined. Null unless failed. |
| `amount` | decimal(16, 2). Amount of the attempt, in the market's currency. |
| `amount_usd` | decimal(26, 2). amount in US dollars, at the exchange rate of payment_date. |
| `payment_date` | date. Calendar day the attempt was made. |
| `attempted_at` | datetime. When the attempt was made. |
<!-- End of columns -->
