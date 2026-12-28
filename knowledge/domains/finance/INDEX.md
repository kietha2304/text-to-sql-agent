# Finance

What the platform earns, how buyers pay, what sellers are paid, and money given back: fees, settlements,
payments, cash on delivery, wallets, withdrawals and refunds.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/finance.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `revenue` | What the platform earns in US dollars: fee revenue plus ad revenue. |
| `revenue_growth_month_over_month` | Change of revenue against the month before, as a fraction. |
| `fee_revenue` | Commission, service fees and transaction fees in US dollars, on the day the order settled. |
| `commission_revenue` | The commission part of fee revenue, in US dollars. |
| `service_fee_revenue` | The part of fee revenue that sellers pay for programmes such as free shipping and cashback, in US dollars. |
| `transaction_fee_revenue` | The part of fee revenue charged for handling the payment, in US dollars. |
| `settled_gmv` | Value of the goods of orders settled in the period, in US dollars. |
| `settled_orders` | Orders whose money was divided between the seller and the platform in the period. |
| `take_rate` | What the platform keeps of each dollar sold, as a fraction: fees divided by the GMV they were charged on, plus ad revenue divided by GMV. |
| `fee_take_rate` | The fee part of the take rate: fee revenue divided by settled GMV, as a fraction. |
| `ad_take_rate` | The advertising part of the take rate: ad revenue divided by GMV, as a fraction. |
| `seller_earnings` | What was released to sellers' wallets for completed orders, after fees, in US dollars. |
| `platform_voucher_discount` | What the platform's own vouchers took off the price of goods sold, in US dollars, by the day of the order. |
| `coin_discount` | What buyers paid with loyalty coins on goods sold, in US dollars, by the day of the order. |
| `shipping_subsidy` | What the platform paid towards delivery of settled orders, in US dollars. |
| `carrier_cost` | What carriers charged for settled orders, in US dollars. |
| `shipping_paid_by_buyers` | What buyers paid for delivery of settled orders, in US dollars. |
| `shipping_subsidy_share` | Shipping subsidy divided by carrier cost, as a fraction. |
| `checkouts` | Purchases started, paid or not. |
| `average_checkout_value` | What buyers were to pay per checkout in US dollars, after vouchers and coins and with shipping, paid or not. |
| `checkout_value` | What buyers were to pay at checkout in US dollars, paid or not. |
| `prepaid_checkouts` | Checkouts with any way to pay except cash on delivery. |
| `paid_prepaid_checkouts` | Prepaid checkouts the buyer finished paying. |
| `checkout_paid_rate` | Share of prepaid checkouts that were paid in the end, as a fraction. |
| `checkouts_with_failed_payment` | Checkouts where at least one attempt to pay failed. |
| `recovered_checkouts` | Checkouts paid after a failed attempt. |
| `payment_recovery_rate` | Share of checkouts with a failed payment that were paid in the end, as a fraction. |
| `payment_attempts` | Attempts to pay with any method except cash on delivery. |
| `failed_payments` | Attempts to pay that failed. |
| `payment_failure_rate` | Failed payments divided by all attempts to pay, as a fraction. |
| `refunds` | Refunds paid to buyers, by the day they were started. |
| `refund_amount` | Money paid back to buyers in US dollars, shipping included. |
| `seller_withdrawals` | Transfers from sellers' wallets to their banks, whether they worked or not. |
| `failed_withdrawals` | Transfers to a bank that failed. |
| `withdrawal_failure_rate` | Failed withdrawals divided by all withdrawals, as a fraction. |
| `average_hours_to_withdraw` | Hours from the request until the money reached the bank, completed withdrawals only. |
<!-- End of metrics -->

Fees count on the day of settlement, sales on the day of the order. `take_rate` allows for that, so do not divide `revenue` by `gmv`.

## Start here

| Question | Use |
| --- | --- |
| Revenue: commission, service and transaction fees | `fct_settlements`, by `release_date` |
| Total revenue or take rate, with advertising | `fct_settlements` plus `spend_usd` from `fct_ad_daily`: see the first example |
| Who pays for delivery, and the shipping subsidy | `fct_settlements` |
| How buyers pay, and how many finish paying | `fct_checkouts`, one row per purchase |
| Why payments fail | `fct_payments`, one row per attempt |
| Cash on delivery against prepaid | `fct_orders` with `fct_shipments` |
| Money into and out of sellers' wallets | `fct_wallet_transactions` |
| Transfers to banks: failures and speed | `fct_withdrawals` |
| Money given back to buyers | `fct_refunds` |

## Tables

| Table | One row per |
| --- | --- |
| [`fct_settlements`](tables/fct_settlements.md) | Completed order: fees, shipping and what the seller receives |
| [`fct_payments`](tables/fct_payments.md) | Payment attempt |
| [`fct_refunds`](tables/fct_refunds.md) | Refund to a buyer |
| [`fct_wallet_transactions`](tables/fct_wallet_transactions.md) | Change of a seller's wallet |
| [`fct_withdrawals`](tables/fct_withdrawals.md) | Transfer from a wallet to a bank |
| [`dim_payment_methods`](tables/dim_payment_methods.md) | Way to pay in a market, with its fee rate |

## Related domains

Orders, checkouts, GMV and exchange rates: commercial. Failed deliveries and returns: logistics.
Vouchers and coins: marketing. Ad spend and ad credit: ads. Shops: sellers.

## Not covered

- Profit: running costs and what the payment providers charge the platform are not in the data
- Targets, budgets and forecasts
- Tax paid by sellers, invoices and accounting entries
- Chargebacks and payment fraud

## Examples

- [Revenue and take rate by month and kind](examples/revenue_by_month_and_kind.sql)
- [Fees left after the discounts the platform pays for](examples/revenue_after_platform_discounts.sql)
- [How buyers pay, and failed payments recovered](examples/payment_method_mix.sql)
- [Why payments fail](examples/payment_failures_by_reason.sql)
- [Cash on delivery against prepaid by market](examples/cod_against_prepaid_by_market.sql)
- [Money into and out of sellers' wallets](examples/seller_wallet_flows.sql)
- [Who pays for delivery](examples/shipping_subsidy_by_service.sql)
- [Were all completed orders settled correctly](examples/settlement_reconciliation.sql)
