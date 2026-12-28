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
