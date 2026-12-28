# Logistics

How parcels travel and what comes back: carriers, delivery times, failed deliveries, returns, disputes,
fulfilment centres and stock.

## Metrics

Use these with `query_metrics` before writing SQL. What each one counts, and what it can be grouped by, is
in [the domain's metrics](../../generated/metrics/logistics.md).

<!-- Metrics: written by scripts/build_table_cards.py -->
| Metric | Meaning |
| --- | --- |
| `parcels` | Parcels by the day the seller arranged shipment. |
| `delivered_parcels` | Parcels that reached the buyer. |
| `failed_deliveries` | Parcels that did not reach the buyer and go back to the seller. |
| `failed_delivery_rate` | Failed deliveries divided by all parcels, as a fraction. |
| `lost_parcels` | Parcels the carrier lost. |
| `cod_parcels` | Parcels the buyer pays for at the door. |
| `failed_cod_deliveries` | Cash on delivery parcels that did not reach the buyer. |
| `cod_refusal_rate` | Refused cash on delivery parcels divided by all of them, as a fraction. |
| `on_time_deliveries` | Parcels delivered within the slowest delivery their service promises. |
| `on_time_delivery_rate` | On-time deliveries divided by delivered parcels, as a fraction. |
| `average_days_in_transit` | Days from pick-up to delivery, delivered parcels only. |
| `median_days_in_transit` | Half of the delivered parcels took this many days or fewer from pick-up to delivery. |
| `delivery_cost` | What carriers charge for every parcel sent, in US dollars, refused and lost ones included. |
| `delivery_cost_per_parcel` | Delivery cost divided by parcels, in US dollars. |
| `failed_delivery_cost` | What carriers charge for parcels that did not reach the buyer, in US dollars. |
| `return_requests` | Requests to return goods or get money back, by the day of the request. |
| `refunded_returns` | Return requests that ended in a refund. |
| `return_acceptance_rate` | Refunded returns divided by return requests, as a fraction. |
| `return_refund_amount` | Value of the refunds on return requests, in US dollars. |
| `disputed_returns` | Return requests the seller contested. |
| `return_dispute_rate` | Disputed returns divided by return requests, as a fraction. |
| `decided_disputes` | Disputed returns with an outcome: refunded or rejected. |
| `disputes_won_by_buyers` | Disputed returns that ended in a refund. |
| `buyer_win_rate` | Disputes won by buyers divided by decided disputes, as a fraction. |
| `average_hours_to_resolve_return` | Hours from the request to its outcome, resolved requests only. |
| `units_delivered` | Pieces on orders that were delivered, by the day of the order. |
| `units_refunded` | Pieces refunded on orders that were delivered, by the day of the order, whether or not the goods came back. |
| `unit_return_rate` | Units refunded divided by units delivered, as a fraction, by the day of the order. |
<!-- End of metrics -->

Failures depend mostly on cash on delivery, so compare carriers and markets with `parcel__is_cod`: see [`fct_shipments`](tables/fct_shipments.md).

## Start here

| Question | Use |
| --- | --- |
| Delivery speed, failures and cost, by carrier or market | `fct_shipments` |
| Late handover by sellers | `fct_shipments`; orders not shipped yet are only in `fct_orders` |
| Where a parcel is, or where time is lost | `fct_parcel_scans` |
| Return requests, reasons and disputes | `fct_returns` |
| Return rate by product or category | `returned_quantity` in `fct_order_items` |
| Stock now: low, out of stock, value | `fct_inventory_levels` |
| How stock changed over time | `fct_inventory_movements` |
| Activity of the fulfilment centres | `fct_shipments` and `fct_inventory_levels`, with `dim_fulfilment_centres` |

## Tables

| Table | One row per |
| --- | --- |
| [`fct_shipments`](tables/fct_shipments.md) | Parcel, which is one order |
| [`fct_parcel_scans`](tables/fct_parcel_scans.md) | Scan of a parcel on its way |
| [`fct_returns`](tables/fct_returns.md) | Return or refund request |
| [`fct_inventory_levels`](tables/fct_inventory_levels.md) | Variant and place: stock now |
| [`fct_inventory_movements`](tables/fct_inventory_movements.md) | Change of a variant's stock |
| [`dim_logistics_channels`](tables/dim_logistics_channels.md) | Carrier and service level in a market |
| [`dim_fulfilment_centres`](tables/dim_fulfilment_centres.md) | Fulfilment centre |

## Related domains

Orders, products and cancellations: commercial. Shipping subsidy, cash on delivery payments and refunds: finance.
Shops and their service: sellers.

## Not covered

- What goods cost the seller, so stock value is at selling price
- Running costs, staff and capacity of the fulfilment centres
- Planned routes, couriers and delivery promises shown to the buyer
- Time at each hub: most domestic parcels have no hub scan
- Who caused a failed delivery, or the reason for it

## Examples

- [Carrier scorecard](examples/carrier_scorecard.sql)
- [What failed deliveries cost](examples/cost_of_failed_deliveries.sql)
- [Orders waiting to ship, and overdue](examples/orders_waiting_to_ship.sql)
- [Return rate by market](examples/return_rate_by_market.sql)
- [Return rate by category](examples/return_rate_by_category.sql)
- [Return reasons and disputes](examples/returns_and_disputes_by_reason.sql)
- [Stock health and what is running out](examples/stock_health_by_category.sql)
- [Fulfilment centre activity](examples/fulfilment_centre_activity.sql)
