# Finance

What the platform earns, how buyers pay, what sellers are paid, and money given back: fees, settlements,
payments, cash on delivery, wallets, withdrawals and refunds.

## 1. Metrics

Fees count on the day of settlement, sales on the day of the order. `take_rate` allows for that, so do not divide
`revenue` by `gmv`.

<!-- Metrics: written by scripts/build_table_cards.py -->
Use them by name with `query_metrics`. The SQL behind each one is in [`metrics/`](metrics/), such as `metrics/revenue.sql`.

| Metric | Meaning | By |
| --- | --- | --- |
| `revenue` | What the platform earns in US dollars: fee revenue plus ad revenue. Before the vouchers, coins and shipping rebates the platform pays for. | A |
| `revenue_growth_month_over_month` | Change of revenue against the month before, as a fraction. Group by metric_time__month. The running month is compared with a whole month, so it looks too low. | A |
| `fee_revenue` | Commission, service fees and transaction fees in US dollars, on the day the order settled. That is about a week after the order was placed. | B |
| `commission_revenue` | The commission part of fee revenue, in US dollars. | B |
| `service_fee_revenue` | The part of fee revenue that sellers pay for programmes such as free shipping and cashback, in US dollars. | B |
| `transaction_fee_revenue` | The part of fee revenue charged for handling the payment, in US dollars. | B |
| `settled_gmv` | Value of the goods of orders settled in the period, in US dollars. The base of the fee part of the take rate. For sales use gmv. | B |
| `settled_orders` | Orders whose money was divided between the seller and the platform in the period. | B |
| `take_rate` | What the platform keeps of each dollar sold, as a fraction: fees divided by the GMV they were charged on, plus ad revenue divided by GMV. | A |
| `fee_take_rate` | The fee part of the take rate: fee revenue divided by settled GMV, as a fraction. | B |
| `ad_take_rate` | The advertising part of the take rate: ad revenue divided by GMV, as a fraction. | A |
| `seller_earnings` | What was released to sellers' wallets for completed orders, after fees, in US dollars. Not what they withdrew to their banks. | B |
| `platform_voucher_discount` | What the platform's own vouchers took off the price of goods sold, in US dollars, by the day of the order. Free shipping is not in it. | C |
| `coin_discount` | What buyers paid with loyalty coins on goods sold, in US dollars, by the day of the order. The platform pays for it. | C |
| `shipping_subsidy` | What the platform paid towards delivery of settled orders, in US dollars. The same money as free-shipping vouchers, so never add the two. | B |
| `carrier_cost` | What carriers charged for settled orders, in US dollars. Refused and lost parcels are not in it: see delivery_cost. | B |
| `shipping_paid_by_buyers` | What buyers paid for delivery of settled orders, in US dollars. | B |
| `shipping_subsidy_share` | Shipping subsidy divided by carrier cost, as a fraction. | B |
| `checkouts` | Purchases started, paid or not. One checkout can become several orders. | D |
| `average_checkout_value` | What buyers were to pay per checkout in US dollars, after vouchers and coins and with shipping, paid or not. | D |
| `checkout_value` | What buyers were to pay at checkout in US dollars, paid or not. Not GMV. | D |
| `prepaid_checkouts` | Checkouts with any way to pay except cash on delivery. The base of the paid rate. | D |
| `paid_prepaid_checkouts` | Prepaid checkouts the buyer finished paying. | D |
| `checkout_paid_rate` | Share of prepaid checkouts that were paid in the end, as a fraction. Cash on delivery is left out. | D |
| `checkouts_with_failed_payment` | Checkouts where at least one attempt to pay failed. | D |
| `recovered_checkouts` | Checkouts paid after a failed attempt. | D |
| `payment_recovery_rate` | Share of checkouts with a failed payment that were paid in the end, as a fraction. | D |
| `payment_attempts` | Attempts to pay with any method except cash on delivery. A buyer who tries again counts again. | E |
| `failed_payments` | Attempts to pay that failed. Not lost sales: most buyers try again. Attempts that expired are not failures. | E |
| `payment_failure_rate` | Failed payments divided by all attempts to pay, as a fraction. Cash on delivery is left out. For the reasons, use failed_payments by payment__failure_reason. | E |
| `refunds` | Refunds paid to buyers, by the day they were started. Cancelled cash on delivery orders have none, so this is not a count of cancellations. | F |
| `refund_amount` | Money paid back to buyers in US dollars, shipping included. About half is for cancellations before delivery: split by refund__refund_reason. Do not divide it by GMV. | F |
| `seller_withdrawals` | Transfers from sellers' wallets to their banks, whether they worked or not. | G |
| `failed_withdrawals` | Transfers to a bank that failed. The money goes back to the wallet. | G |
| `withdrawal_failure_rate` | Failed withdrawals divided by all withdrawals, as a fraction. Those of the last days are still processing. | G |
| `average_hours_to_withdraw` | Hours from the request until the money reached the bank, completed withdrawals only. | G |

### Group by and filter on

Every metric here: `metric_time`, `calendar_day`, `market`, `calendar_day__…`, `market__…`. Dates take a grain: `metric_time__month`. The letter under By adds:

- **A:** `shop`, `shop__…`
- **B:** `order`, `shop`, `order__…`, `order__buyer__…`, `order__delivery_service__…`, `settlement__…`, `shop__…`
- **C:** `buyer`, `delivery_service`, `shop`, `buyer__…`, `delivery_service__…`, `order__…`, `shop__…`
- **D:** `buyer`, `buyer__…`, `checkout__…`
- **E:** `buyer`, `buyer__…`, `payment__…`
- **F:** `buyer`, `order`, `shop`, `buyer__…`, `order__…`, `order__delivery_service__…`, `refund__…`, `shop__…`
- **G:** `shop`, `shop__…`, `withdrawal__…`

`…` stands for one of these names, as in `market__market_name`. The links explain them.

| Prefix | Names |
| --- | --- |
| [`buyer__…`](../growth/tables/dim_users.md) | `city`, `favourite_category`, `first_order_date`, `is_repeat_buyer`, `is_seller`, `member_since`, `signup_platform`, `signup_source`, `user_status` |
| [`calendar_day__…`](../commercial/tables/dim_dates.md) | `day_name`, `is_double_day`, `is_payday_period`, `is_weekend` |
| [`checkout__…`](../commercial/tables/fct_checkouts.md) | `checkout_date`, `has_failed_payment`, `is_paid`, `payment_method_type`, `platform` |
| [`delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | `carrier_name`, `service_level` |
| [`market__…`](../commercial/tables/dim_markets.md) | `market_name` |
| [`order__…`](../commercial/tables/fct_orders.md) | `cancel_reason`, `cancelled_by`, `is_cancelled`, `is_cod`, `is_completed`, `is_confirmed`, `is_delivered`, `is_first_order`, `is_late_shipment`, `is_shipped`, `order_date`, `order_source`, `order_status`, `payment_method_type`, `platform` |
| [`order__buyer__…`](../growth/tables/dim_users.md) | The same as `buyer__…` |
| [`order__delivery_service__…`](../logistics/tables/dim_logistics_channels.md) | The same as `delivery_service__…` |
| [`payment__…`](tables/fct_payments.md) | `failure_reason`, `is_successful`, `payment_date`, `payment_method_type`, `payment_status` |
| [`refund__…`](tables/fct_refunds.md) | `refund_date`, `refund_reason`, `refund_status` |
| [`settlement__…`](tables/fct_settlements.md) | `release_date` |
| [`shop__…`](../sellers/tables/dim_shops.md) | `fulfilment_type`, `in_cashback_programme`, `in_free_shipping_programme`, `is_cross_border`, `joined_date`, `ships_from_country`, `shop_name`, `shop_status`, `shop_type` |
| [`withdrawal__…`](tables/fct_withdrawals.md) | `request_date`, `withdrawal_status` |
<!-- End of metrics -->

## 2. Examples

SQL to run or adapt, by the question it answers.

- [Revenue and take rate by month and kind, advertising included](examples/revenue_by_month_and_kind.sql)
- [Fees left after the discounts the platform pays for](examples/revenue_after_platform_discounts.sql)
- [How buyers pay, and failed payments recovered](examples/payment_method_mix.sql)
- [Why payments fail](examples/payment_failures_by_reason.sql)
- [Cash on delivery against prepaid, by market](examples/cod_against_prepaid_by_market.sql)
- [Money into and out of sellers' wallets](examples/seller_wallet_flows.sql)
- [Who pays for delivery: buyers, the platform or sellers](examples/shipping_subsidy_by_service.sql)
- [Whether all completed orders were settled correctly](examples/settlement_reconciliation.sql)

## 3. Tables

Read a table's notes before using it. They hold its traps and columns.

| Table | One row per | Use it for |
| --- | --- | --- |
| [`fct_settlements`](tables/fct_settlements.md) | Completed order | Fees, delivery costs and what the seller receives, by `release_date` |
| [`fct_checkouts`](../commercial/tables/fct_checkouts.md) in commercial | Checkout | How buyers pay, and how many finish paying |
| [`fct_payments`](tables/fct_payments.md) | Payment attempt | Why payments fail |
| [`fct_refunds`](tables/fct_refunds.md) | Refund to a buyer | Money given back |
| [`fct_wallet_transactions`](tables/fct_wallet_transactions.md) | Change of a seller's wallet | Money into and out of wallets |
| [`fct_withdrawals`](tables/fct_withdrawals.md) | Transfer from a wallet to a bank | Failures and speed |
| [`dim_payment_methods`](tables/dim_payment_methods.md) | Way to pay in a market | Its fee rate |

## 4. Not here

In another domain:

- commercial: orders, GMV, exchange rates
- logistics: failed deliveries, returns
- marketing: vouchers, coins
- ads: ad spend, ad credit
- sellers: shops

Not in the data:

- Profit: running costs and what the payment providers charge the platform are missing
- Targets, budgets and forecasts
- Tax paid by sellers, invoices and accounting entries
- Chargebacks and payment fraud
