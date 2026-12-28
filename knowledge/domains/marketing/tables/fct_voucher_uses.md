# fct_voucher_uses

The table for what vouchers cost. One row per voucher used on an order, so an order can have up to three rows.

## Traps

- **Cost counts only sales.** Filter `is_confirmed AND NOT is_cancelled`. Without it, cost comes out about 9% too high.
- **Never add up `order_items_amount` over rows.** About one voucher order in ten has several vouchers, and sales with vouchers come out about 15% too high. Group by `order_id` first and take `max(order_items_amount_usd)`.
- **Always split cost by `funded_by`.** Shops pay for their own vouchers, about a fifth of the total. Only `funded_by = 'platform'` is a cost to the platform.
- **About half the cost is free shipping**, which comes off the delivery charge, not the goods. Leave out `voucher_type = 'free_shipping'` for a discount on goods. The same money is also in the shipping rebate in finance, so do not add the two.
- Discount rate is `sum(discount_amount_usd) / sum(order_items_amount_usd)` within one `funded_by` and `voucher_type`, where an order appears once.
- Orders with a voucher are larger, partly because vouchers have a minimum spend. That does not show the voucher raised sales.

## Joins

`voucher_id` to `dim_vouchers`, `order_id` to `fct_orders`. Group by order before joining to `fct_orders` or `fct_order_items`.
