# dim_affiliates

One row per affiliate, as they are now.

## Traps

- **`active` means not suspended, not selling.** For affiliates who sell, count `affiliate_id` in `fct_affiliate_conversions` for the period.
- Suspended affiliates still have past sales, and some rank high. Say so, or leave them out, in a list of affiliates to work with.
- **One affiliate in each market brings in roughly a fifth of affiliate sales.** Averages per tier or channel mostly show that one, so check without them.

## Joins

`affiliate_id` to `fct_affiliate_conversions`. `user_id` is the affiliate's own account, not the buyer's.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per user in the affiliate programme: they share product links and earn commission on the orders that follow.

| Column | Description |
| --- | --- |
| `affiliate_id` | bigint. Primary key. |
| `user_id` | bigint. The affiliate's account. |
| `market_code` | varchar. Market the affiliate promotes in. |
| `tier` | varchar. standard, premium or key_opinion_leader. Higher tiers earn a higher commission. |
| `main_channel` | varchar. Where the affiliate mostly shares links: tiktok, facebook, instagram, youtube, blog or messaging. |
| `follower_count` | int. Audience size the affiliate declared. |
| `affiliate_status` | varchar. active or suspended. |
| `joined_at` | datetime. When the user joined the programme. |
<!-- End of columns -->
