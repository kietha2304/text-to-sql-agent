# dim_categories

One row per level 3 category, with levels 2 and 1 above it.

## Traps

- **Level 1 and 2 names repeat over many rows.** Join on `category_id` (level 3) only. Joining on `level1_category_id` multiplies rows.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per level 3 category, the level products are listed in, with the two levels above it. The category tree is shared by all markets.

| Column | Description |
| --- | --- |
| `category_id` | bigint. Primary key: the level 3 category. |
| `category_name` | varchar. Name shown in the navigation. |
| `level2_category_id` | bigint. The category one level up. |
| `level2_category_name` | varchar. Name of that level 2 category. |
| `level1_category_id` | bigint. The top-level category. Commission rates are set at this level. |
| `level1_category_name` | varchar. Name of the top-level category. |
| `is_active` | boolean. False once the category is closed to new listings. |
<!-- End of columns -->
