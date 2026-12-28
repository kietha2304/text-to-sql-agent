# fct_shop_follows

## Traps

- **Filter `is_active`** for followers now. It then matches `follower_count` in `dim_shops`. Without it the count is about 9% too high.
- **New followers in a month** are rows by `follow_date`, with or without `is_active`. Net growth also needs the unfollows, which are rows with `NOT is_active` by the day of `updated_at`.
- Closed and suspended shops keep their followers.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per user following a shop, now or in the past: a follow that was undone stays, with is_active false. Followers see the shop's new products and vouchers in their feed. follow_date is in the time zone of the shop's market.

| Column | Description |
| --- | --- |
| `follow_id` | bigint. Primary key. |
| `user_id` | bigint. The follower. |
| `shop_id` | bigint. The shop followed. |
| `market_code` | varchar. Market the shop sells in. |
| `is_active` | boolean. False once the user has unfollowed. |
| `follow_date` | date. Calendar day the user started following. |
| `followed_at` | datetime. When the user started following. |
| `updated_at` | datetime. When the row last changed. For a follow that is no longer active, about when the user unfollowed. |
<!-- End of columns -->
