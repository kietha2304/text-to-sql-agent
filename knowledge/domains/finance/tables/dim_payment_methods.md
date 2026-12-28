# dim_payment_methods

## Traps

- **The same kind of method is several rows**: one per name and market. Group by `method_type` to compare markets.
- `fee_rate` applies to what the buyer paid, not to GMV, so transaction fees divided by GMV come out slightly different.
- `fee_rate` is what sellers pay the platform, not what the payment provider charges the platform.

## Joins

`payment_method_id` to `fct_payments`, `fct_checkouts` and `fct_orders`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per way a buyer can pay in a market.

| Column | Description |
| --- | --- |
| `payment_method_id` | bigint. Primary key. |
| `market_code` | varchar. Market the method is offered in. |
| `method_type` | varchar. cod (cash on delivery), e_wallet, card, bank_transfer or pay_later. |
| `payment_method_name` | varchar. Name shown at checkout. |
| `fee_rate` | decimal(6, 4). Transaction fee the seller is charged for orders paid this way, as a fraction of what the buyer paid (0.02 = 2%). |
| `is_cod` | boolean. True for cash on delivery. |
| `is_active` | boolean. False once the method is withdrawn. |
<!-- End of columns -->
