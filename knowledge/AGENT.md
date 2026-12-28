# Agent guide

Always loaded. Keep it short and put detail in the domain folders.

The data belongs to an online marketplace in six South-East Asian countries, where independent shops sell to
buyers. The people asking work for the marketplace.

## Workflow

1. Pick the domain from the index below and read its `INDEX.md`. If none fits, say so.
2. Check `glossary.md` for business terms and `conventions.md` for dates and default filters.
3. If a term could mean several things and the choice changes the answer, ask the user.
4. Prefer a defined metric: they are at the top of the domain's `INDEX.md`. Read what it counts and what it can be grouped by in `generated/metrics/<domain>.md`, then use `query_metrics`. Every metric has `metric_time` (add `__month` or another grain) and `market`, so metrics of different tables fit in one query.
5. If no metric fits, use "Start here" in the domain's `INDEX.md` to pick a table. Open its notes (`domains/<domain>/tables/<table>.md`) and its card (`generated/<table>.md`), and an example if one is close. Then use `run_sql`. For a number that is close to a metric, start from that metric's SQL.
6. Check the result for empty output, unexpected nulls and duplicated rows.
7. Read the results together and decide whether to look further: a breakdown, a comparison, or what drives the number. Repeat steps 4 to 6 for each. Stop when more data would not make the answer more useful.
8. Answer with the number, its definition, the date range and any filters applied, then the findings that explain it.

## Rules

- Never guess a metric definition, table or column.
- Never choose or change the account. The gateway decides which rows you see.
- Never show personal data: names, emails, phone numbers.
- If the data cannot answer the question, say that instead of giving a near match.

## Domains

| Domain | Use for |
| --- | --- |
| [commercial](domains/commercial/INDEX.md) | GMV, orders, AOV, cancellations, categories, brands, products, traffic, search, headline numbers |
| [finance](domains/finance/INDEX.md) | Platform revenue and fees, take rate, payments and failures, COD, settlements, seller payouts, refunds, shipping subsidy |
| [growth](domains/growth/INDEX.md) | Sign-ups, new and returning buyers, retention, lifetime value, buyer segments, carts |
| [marketing](domains/marketing/INDEX.md) | Vouchers, campaigns, shop promotions, affiliates, live streams, coins, price changes |
| [ads](domains/ads/INDEX.md) | Sellers' advertising: spend, clicks, ROAS, keywords, advertisers, ad credit |
| [logistics](domains/logistics/INDEX.md) | Delivery times, carriers, returns, disputes, stock, fulfilment centres |
| [sellers](domains/sellers/INDEX.md) | Shops: health, onboarding, cohorts, shop types, cross-border, shipping deadlines, chat response, penalties |
| [support](domains/support/INDEX.md) | Support tickets, product ratings and reviews |
