# M3 - Multi-source Data Integration

## Contributor
- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Project: QuickCart
- Hackathon: Day 05

## Objective
Integrate five cleaned datasets into a consistent
order-line-level sales fact without record multiplication
or financial distortion.

## Technical Implementation
- PySpark DataFrame API.
- Customer and product master enrichment.
- Left joins to preserve valid order lines.
- Payment aggregation at order_id grain.
- Delivery selection using window functions.
- Left anti joins for unmatched records.
- Missing payment and delivery indicators.
- Decimal-based financial reconciliation.
- Parquet output and readback validation.

## Integration Grain
The integrated sales dataset contains one record per
accepted order_line_id.

Payment amounts and delivery summaries are order-level
measures. They must not be summed repeatedly across
multiple order lines.

## Actual Execution Results

| Metric | Result |
|---|---:|
| Integrated order lines | 99,200 |
| Unique order lines | 99,200 |
| Gross sales | 3,661,254,564.76 |
| Discount | 364,646,961.58 |
| Net sales | 3,296,607,603.18 |
| Missing master references | 0 |
| Orders missing payments | 5,052 |
| Orders missing deliveries | 10,071 |
| Unmatched payment records | 853 |
| Unmatched delivery records | 821 |
| Execution time | 6.42 seconds |
| Integration checks | 6/6 PASS |
| Parquet readback | PASS |

## Curated Outputs
- data/curated/integrated_sales/
- data/curated/payment_order_summary/
- data/curated/delivery_order_summary/
- data/curated/unmatched_payments/
- data/curated/unmatched_deliveries/

## Business Decisions
- Preserve all accepted order lines.
- Retain unmatched payment and delivery records.
- Aggregate payment attempts before joining.
- Preserve original payment records in cleaned storage.
- Prevent sales inflation through grain-aware joins.

## Implementation and Reports
- [Integration Script](../src/integration.py)
- [Validation Report](../data/reports/integration_validation.csv)
- [Reconciliation Report](../data/reports/integration_reconciliation.csv)
- [Execution Log](../logs/integration_execution.log)

## Execution Evidence
- [Multi-source Integration](screenshots/Deekshith/15_Multi_Source_Integration.png)
- [Unmatched Records](screenshots/Deekshith/16_Unmatched_Records.png)

## Reproduction

    python src/integration.py

## Limitations
- Execution uses local Spark.
- Payment status is a derived summary classification.
- Delivery selection uses available delivery and dispatch
  dates rather than a dedicated event timestamp.
- Synthetic base data contains one line per order.
- Partitioned storage is implemented separately in M6.

## Conclusion
All six integration validation checks and Parquet
readback validation passed successfully.
