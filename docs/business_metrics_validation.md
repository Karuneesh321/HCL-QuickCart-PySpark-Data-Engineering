# Business Metrics and Validation

## Source of truth

Dashboard totals use `data/curated/integrated_sales` from the full-refresh run. The repository's `integration_reconciliation.csv`, `integration_validation.csv`, and `parquet_partition_summary.csv` document the accepted dataset and reconciliation. `data/curated/incremental_snapshot` is a separate cumulative snapshot and is not mixed into these metrics.

## Definitions

| Metric | Definition |
|---|---|
| Orders | Distinct `order_id` in the selected order lines |
| Order lines | Count of rows / unique `order_line_id` |
| Gross sales | Sum of `gross_amount` by order line |
| Discounts | Sum of order-line `discount` |
| Net sales | Sum of order-line `net_sales` |
| Payment status | One integrated status per distinct order |
| Missing payment/delivery | Distinct orders flagged missing in the integrated fact |
| Delivery duration | Mean of available order-level `delivery_duration_days` |

Payment amounts and delivery summaries are order-level attributes. They are never summed after joining to order lines. There are no unmatched records joined into the sales fact; their counts are reported separately in the source reconciliation output.

## Full-refresh validated values

| Metric | Value |
|---|---:|
| Orders | 99,200 |
| Order lines | 99,200 |
| Gross sales | $3,661,254,564.76 |
| Discounts | $364,646,961.58 |
| Net sales | $3,296,607,603.18 |
| Orders missing payments | 5,052 |
| Orders missing deliveries | 10,071 |
| Unmatched payment records | 853 |
| Unmatched delivery records | 821 |

The generator writes `dashboard_validation.csv` and stops with an error if line count, unique line count, financial totals, or missing payment/delivery counts do not match the existing source reports.
