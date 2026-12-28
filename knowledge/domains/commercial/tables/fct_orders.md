# fct_orders

The source for GMV, orders, buyers and AOV. One row per order, one shop per order.

## Traps

- **It holds every order.** For sales, filter `is_confirmed AND NOT is_cancelled`. Without it, sales come out about 9% too high.
- **One checkout can make several orders.** For what a buyer paid in one go, use `fct_checkouts`.
- **`items_amount` is GMV; `total_amount` is what the buyer paid**, after vouchers and coins and with shipping.
- **Fee and escrow columns are null until the order settles**, so recent orders look as if they earned nothing. For revenue by month use `fct_settlements`, by `release_date`.
- **For new buyers use `first_order_date` in `dim_buyers`**, not `is_first_order`, which stays true if that order is cancelled later and so counts slightly too many.
- **A cancelled order can have been shipped.** Failed deliveries and returned parcels end as cancelled, and are more than half of all cancellations.
- `cancel_reason = 'payment_timeout'` means the buyer never paid. `is_confirmed` already leaves those orders out.
- Buyers and shops cannot be added up over days or months. Count them again for the whole period.
- `is_late_shipment` is null until pickup. An overdue parcel that has not shipped is not counted as late.

## Joins

`shop_id` to `dim_shops`, `user_id` to `dim_buyers`, `order_id` to `fct_order_items` (several rows per order, so do not add up order amounts after that join).

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per order: what one buyer bought from one shop in one checkout. Each order is one parcel and is settled with the shop on its own. Every order is here, unpaid and cancelled ones included: for sales keep is_confirmed, and leave out is_cancelled unless cancelled orders should count. Amounts are in the market's currency unless the name ends in _usd. The fee and escrow columns are empty until the order completes and is settled. order_date is in the market's time zone.

| Column | Description |
| --- | --- |
| `order_id` | bigint. Primary key. |
| `order_sn` | varchar. Order number shown to the buyer and the seller. Unique. |
| `checkout_id` | bigint. Checkout the order came from. |
| `user_id` | bigint. The buyer. |
| `shop_id` | bigint. The shop that sold it. |
| `market_code` | varchar. Market the order was placed in. |
| `currency_code` | varchar. Currency of the amounts. |
| `logistics_channel_id` | bigint. Delivery service the buyer chose. |
| `payment_method_id` | bigint. How the buyer chose to pay at checkout. |
| `payment_method_type` | varchar. Kind of that payment method: cod (cash on delivery), e_wallet, card, bank_transfer or pay_later. |
| `platform` | varchar. Where the buyer checked out: android, ios or web. |
| `order_source` | varchar. What led to the order: organic browsing, search, ads, affiliate, live or campaign. |
| `order_status` | varchar. unpaid until payment arrives, to_ship while the seller packs, shipped, delivered, completed once the buyer confirms or the confirmation period passes, or cancelled. |
| `is_confirmed` | boolean. False while the order is unpaid, and for an order cancelled because the buyer never paid (cancel_reason payment_timeout): such an order was never a sale. True for every other order, including those cancelled later. |
| `is_cancelled` | boolean. True when the order status is cancelled, whoever cancelled it and for whatever reason. |
| `is_completed` | boolean. True once the buyer confirmed receipt or the confirmation period passed and the money was released to the seller. |
| `cancel_reason` | varchar. Why the order was cancelled, for example payment_timeout, changed_mind, out_of_stock or delivery_failed. Null unless cancelled. |
| `cancelled_by` | varchar. buyer, seller or system. Null unless cancelled. |
| `is_cod` | boolean. True when the buyer pays the courier in cash on delivery. |
| `is_first_order` | boolean. True for the buyer's first confirmed order: the lowest order id among their orders that were paid for or are to be paid on delivery. Stays true if that order is cancelled later. |
| `order_date` | date. Calendar day the buyer placed the order. |
| `ordered_at` | datetime. When the buyer placed the order. |
| `item_count` | bigint. Lines on the order. |
| `total_quantity` | bigint. Units ordered, summed over the lines. |
| `items_amount` | decimal(16, 2). Value of the goods: unit price times quantity over the order's lines, after the seller's own price discounts and before vouchers, coins and shipping. This is the sales figure (GMV). |
| `shop_voucher_amount` | decimal(14, 2). Taken off by a voucher the shop issued. Borne by the seller. |
| `platform_voucher_amount` | decimal(14, 2). Taken off by a platform voucher. Borne by the platform: the seller is still paid for it. |
| `coins_redeemed_amount` | decimal(14, 2). Paid with loyalty coins, in the order's currency. Borne by the platform. |
| `shipping_fee` | decimal(14, 2). Delivery charge for the parcel before any shipping discount. |
| `shipping_discount_amount` | decimal(14, 2). Taken off the delivery charge by a free-shipping voucher. |
| `total_amount` | decimal(16, 2). What the buyer pays: items_amount less shop_voucher_amount, platform_voucher_amount and coins_redeemed_amount, plus shipping_fee less shipping_discount_amount. |
| `refunded_amount` | decimal(26, 2). Sum of the completed refunds against the order, for a cancellation or a return. 0 when there is none. |
| `commission_fee` | decimal(14, 2). The marketplace's commission on the order, from its settlement. Null until the order is settled. |
| `service_fee` | decimal(14, 2). Fee for the free-shipping and cashback programmes the shop has joined, from the settlement. Null until the order is settled. |
| `transaction_fee` | decimal(14, 2). Payment handling fee at the rate of the payment method, from the settlement. Null until the order is settled. |
| `platform_fee_amount` | decimal(16, 2). What the platform earns on the order: commission_fee plus service_fee plus transaction_fee. Null until the order is settled. |
| `escrow_amount` | decimal(16, 2). What reached the seller's wallet for the order, after fees, refunds and shipping. Null until the order is settled. |
| `usd_rate` | decimal(18, 10). US dollars for one unit of the order's currency on order_date. Null when dim_exchange_rates has no rate for that day. |
| `items_amount_usd` | decimal(26, 2). items_amount in US dollars, at the exchange rate of order_date. |
| `total_amount_usd` | decimal(26, 2). total_amount in US dollars, at the exchange rate of order_date. |
| `platform_fee_amount_usd` | decimal(26, 2). platform_fee_amount in US dollars, at the exchange rate of order_date, not of the day the order was settled. |
| `ship_by_at` | datetime. Deadline for handing the parcel to the carrier, set when the order is paid from the longest days_to_ship of its products. |
| `paid_at` | datetime. When payment arrived. For cash on delivery, when the courier collected it. |
| `shipped_at` | datetime. When the carrier picked the parcel up. |
| `delivered_at` | datetime. When the parcel was delivered. |
| `completed_at` | datetime. When the order completed and its money was released to the seller. |
| `cancelled_at` | datetime. When the order was cancelled. |
| `is_late_shipment` | boolean. True when the carrier picked the parcel up after ship_by_at. Null until the parcel is picked up, so an overdue order that has not shipped yet is not flagged. |
| `hours_to_ship` | double. Hours from payment to pickup by the carrier, to one decimal. For cash on delivery the clock starts when the order is placed. Null until the parcel is picked up. |
| `hours_to_deliver` | double. Hours from pickup by the carrier to delivery, to one decimal. Null until delivered. |
<!-- End of columns -->
