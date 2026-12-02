# Bayou Brew Coffee Co. — End-to-End Data Platform

A working proof of concept by **ByePJ**: a fictional 3-location coffee chain in Baton Rouge
and New Orleans, taken from raw point-of-sale data to a live dashboard, on a $0 stack.

```
 Neon Postgres          Python            BigQuery              dbt                 Looker Studio
 (point of sale)  ──▶  (extract/load) ──▶  raw  ──▶  staging  ──▶  marts  ──▶  dashboard (public link)
       ▲
 daily sales simulator          ⏰ GitHub Actions runs everything every morning
```

## What's in it

| Layer | Tool | What it does |
|---|---|---|
| Source | Neon Postgres | 6 tables: locations, products, employees, customers, orders, order_items (~225k orders/yr) |
| Simulation | Python + Faker | Morning rush, weekend patterns, seasonal menu (King Cake Latte at Mardi Gras), growth, a mid-year price increase, refunds |
| Ingestion | Python | Full reload of every table into BigQuery `raw` each run |
| Transformation | dbt | `staging` cleans data (emails, phone formats, types); `marts` builds a star schema + `obt_sales` for reporting |
| Quality | dbt tests | 40+ tests: unique/not-null keys, relationships, accepted values, revenue ties out to the cent |
| Orchestration | GitHub Actions | Daily at ~5am Central, plus a manual "Run workflow" button |
| Dashboard | Looker Studio | Shared by link, no login required |

## Data model (marts)

- `fct_orders` — one row per order (revenue, items, channel, daypart)
- `fct_order_items` — one row per product sold (revenue, cost, gross profit)
- `dim_customer` — lifetime value + segment (VIP / Regular / Occasional / Lapsed)
- `dim_product`, `dim_location`, `dim_employee`, `dim_date`
- `obt_sales` — flat table that powers the dashboard

## Run it

| Script (double-click on Mac) | Purpose |
|---|---|
| `setup.command` | One-time: Python environment + packages |
| `run_pipeline.command` | Seed (first time) → new sales → load → dbt build + tests |
| `publish.command` | Push to GitHub, store secrets, start the cloud schedule |

Secrets live in `.env` and `keys/` locally and in GitHub Actions secrets (`NEON_URL`, `GCP_SA_KEY`), never in the repo.
