# dim_categories

One row per level 3 category, with levels 2 and 1 above it.

## Traps

- **Level 1 and 2 names repeat over many rows.** Join on `category_id` (level 3) only. Joining on `level1_category_id` multiplies rows.
