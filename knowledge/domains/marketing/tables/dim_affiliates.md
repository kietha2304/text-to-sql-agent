# dim_affiliates

One row per affiliate, as they are now.

## Traps

- **`active` means not suspended, not selling.** For affiliates who sell, count `affiliate_id` in `fct_affiliate_conversions` for the period.
- Suspended affiliates still have past sales, and some rank high. Say so, or leave them out, in a list of affiliates to work with.
- **One affiliate in each market brings in roughly a fifth of affiliate sales.** Averages per tier or channel mostly show that one, so check without them.

## Joins

`affiliate_id` to `fct_affiliate_conversions`. `user_id` is the affiliate's own account, not the buyer's.
