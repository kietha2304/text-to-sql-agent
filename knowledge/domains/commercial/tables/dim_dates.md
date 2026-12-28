# dim_dates

One row per calendar day.

## Traps

- **It runs from 2022 to about two months ahead**, far beyond the order data. Limit it to the dates you need, or empty days will look like zero sales.
- `is_double_day` and `is_payday_period` say what kind of day it is, not whether a campaign ran. Campaigns are in `dim_platform_campaigns`.
