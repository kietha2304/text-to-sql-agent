# fct_shop_follows

## Traps

- **Filter `is_active`** for followers now. It then matches `follower_count` in `dim_shops`. Without it the count is about 9% too high.
- **New followers in a month** are rows by `follow_date`, with or without `is_active`. Net growth also needs the unfollows, which are rows with `NOT is_active` by the day of `updated_at`.
- Closed and suspended shops keep their followers.
