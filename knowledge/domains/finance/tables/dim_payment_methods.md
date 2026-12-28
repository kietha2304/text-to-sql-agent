# dim_payment_methods

## Traps

- **The same kind of method is several rows**: one per name and market. Group by `method_type` to compare markets.
- `fee_rate` applies to what the buyer paid, not to GMV, so transaction fees divided by GMV come out slightly different.
- `fee_rate` is what sellers pay the platform, not what the payment provider charges the platform.

## Joins

`payment_method_id` to `fct_payments`, `fct_checkouts` and `fct_orders`.
