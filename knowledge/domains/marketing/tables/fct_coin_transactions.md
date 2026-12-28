# fct_coin_transactions

Every change of a user's coins. `coins` is positive when given and negative when taken.

## Traps

- **A balance needs the whole history.** Coins outstanding on a day is `sum(coins)` of every row up to that day. A date filter gives only the change over the period.
- **Coins given are not yet a cost.** The platform pays when they are spent: `spent_order` less `refunded`. Many expire instead, and by now more expire each month than are spent.
- **Leave `refunded` out of coins earned.** It gives back coins spent on orders that were cancelled.
- **Expiry only starts about three months into the data**, so do not compare the first months with later ones.
- Coins are worth the same in every market, so they can be added up across markets. Multiply by 0.01 for US dollars.
- Spending is on the day of the transaction and includes orders cancelled later. For coins used on sales, use `coins_redeemed_amount * usd_rate` on `fct_orders` with the sales filter.

## Joins

`order_id` to `fct_orders` (null for check-ins and expiry), `user_id` to `dim_buyers` with a left join: users who never ordered are not in it.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

The ledger of loyalty coins: one row per change of a user's coins. Earned on completed orders, reviews and daily check-ins, spent at checkout, given back and expired. Rows are only ever added, and a user's rows add up to their coin balance. transaction_date is in the time zone of the user's market.

| Column | Description |
| --- | --- |
| `coin_transaction_id` | bigint. Primary key. |
| `user_id` | bigint. User whose coins changed. |
| `market_code` | varchar. Market of the user's account. |
| `transaction_type` | varchar. earned_order, earned_review, earned_check_in, spent_order, refunded (coins given back for a cancelled order) or expired. |
| `coins` | int. Coins added (positive) or taken (negative). One coin is worth one hundredth of a US dollar in the market's currency. |
| `order_id` | bigint. Order the coins were earned on or spent on. Null for check-ins and expiry. |
| `transaction_date` | date. Calendar day the coins changed. |
| `transacted_at` | datetime. When the coins changed. |
<!-- End of columns -->
