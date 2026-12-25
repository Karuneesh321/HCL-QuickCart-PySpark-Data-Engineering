# Dashboard Build Summary

- Source: full-refresh `data/curated/integrated_sales` Parquet.
- Generated extracts: 2026-12-25.
- Order-line rows / unique line IDs: 99,200 / 99,200.
- Gross sales: $3,661,254,564.76.
- Discounts: $364,646,961.58.
- Net sales: $3,296,607,603.18.
- Orders missing payment / delivery: 5,052 / 10,071.
- Unmatched payment / delivery rows: 853 / 821.
- Mean available delivery duration: 3.99 days.
- Validation: 9/9 dashboard reconciliation checks PASS (`dashboard_validation.csv`).
- Deliverables: Streamlit app, reporting generator, Power BI-ready CSV extracts, metric definitions and validation documentation.

The cumulative incremental snapshot was not combined with the full-refresh source. A PBIX was not generated; the model relationship and measures are documented for manual Power BI setup.
