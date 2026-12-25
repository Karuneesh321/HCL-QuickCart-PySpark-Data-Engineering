# QuickCart Executive Dashboard

## Run

Install `python -m pip install -r requirements-dashboard.txt`, generate extracts with `python src/dashboard_reporting.py`, then launch with `streamlit run dashboard/app.py`.

The dashboard reads the generated CSV extracts from `reports/dashboard/`. It provides a date range and sales channel filter, sales KPIs, daily/monthly trends, category/channel revenue, top products/customers, payment and delivery status, delivery duration and reconciliation indicators.

## Source and grain

The default source is `data/curated/integrated_sales`, the full-refresh Parquet fact. It is one row per accepted `order_line_id`. Gross, discount and net sales sum at that grain. Orders are distinct `order_id` values. Payment and delivery fields are collapsed to one representative row per order before missing-record and duration measures are calculated. Payment amounts are excluded from sales aggregates.

The cumulative incremental snapshot is not combined with this source. It includes the full-refresh records plus accepted incremental records, so treating it as a delta or appending it to the full-refresh would double count.

To build from a different explicit source: `python src/dashboard_reporting.py --source data/curated/incremental_snapshot/<snapshot-id>/integrated_sales --output reports/dashboard/incremental`. Its validation expectations must be adjusted for that source before using it as a validated full-refresh report.

## Power BI

Import `order_line_fact.csv` as the sales fact and `order_summary.csv` as the order-grain table. Relate them by `order_id` with a many-to-one relationship from order lines to orders. Use `order_line_fact.csv` for financial sums and `order_summary.csv` for payment/delivery status, missing record counts and delivery duration. Do not sum any order-level amount from the order table after relating it to the line fact. No PBIX has been generated; report canvas interaction and saving a PBIX remain manual.
