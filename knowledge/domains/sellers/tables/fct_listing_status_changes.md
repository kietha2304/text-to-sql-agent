# fct_listing_status_changes

## Traps

- **There is no approval rate.** Every recorded review ends in `active`. Rejections are not in the data, so "100% approved" is not a finding. What the platform acts on shows as bans of listings that were already on sale.
- **Bans and delistings start only when the order history does**, while listings go back further. Earlier months are not free of bans.
- **Listings approved before that date are mostly the opening stock**: they climb to over three times the later level, then drop at once. Do not report a fall in new listings.
- **`delisted` is not a punishment.** About half are the seller's request; the rest are out of stock or the shop closing.
- **Bans have three reasons**: `prohibited_item`, `wrong_category` and `counterfeit`, of similar size. Two of them do not add up to the total.

## Joins

`product_id` to `dim_products`, several rows per product. For the status now, use `product_status` there.
