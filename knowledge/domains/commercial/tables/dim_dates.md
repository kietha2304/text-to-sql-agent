# dim_dates

One row per calendar day.

## Traps

- **It runs from 2022 to about two months ahead**, far beyond the order data. Limit it to the dates you need, or empty days will look like zero sales.
- `is_double_day` and `is_payday_period` say what kind of day it is, not whether a campaign ran. Campaigns are in `dim_platform_campaigns`.

<!-- Columns: written by scripts/build_table_cards.py -->
## Columns

One row per calendar day, from 1 January 2022 to 60 days after the day the table was built, with the sale days a marketplace plans its year around.

| Column | Description |
| --- | --- |
| `date_day` | date. The day. Primary key. |
| `year` | int. Calendar year. |
| `quarter` | int. Quarter of the year, 1 to 4. |
| `quarter_name` | varchar. Year and quarter, for example 2026-Q4. The same format as the quarter of penalty points. |
| `month` | int. Month of the year, 1 to 12. |
| `month_name` | varchar. Name of the month in English. |
| `month_start` | date. First day of the month the day falls in. |
| `week_start` | date. Monday of the week the day falls in. |
| `day_of_week` | int. Day of the week, 1 (Monday) to 7 (Sunday). |
| `day_name` | varchar. Name of the weekday in English. |
| `is_weekend` | boolean. True for Saturday and Sunday. |
| `is_double_day` | boolean. True when the day of the month equals the number of the month (1.1, 2.2 and so on to 12.12), the days of the largest sales. |
| `is_payday_period` | boolean. True on the 15th and from the 25th to the end of the month, when salaries are paid in most of the markets. |
<!-- End of columns -->
