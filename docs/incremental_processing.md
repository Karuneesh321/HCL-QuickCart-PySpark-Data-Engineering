# A2 - Watermark-Based Incremental Processing

## Contributor
- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Project: QuickCart
- Hackathon: Day 05

## Objective
Process newly arriving order batches without duplicating
existing records or changing previously validated totals.

## Implementation
- Order-date watermark filtering.
- Reusable PySpark cleansing functions.
- Business-key left anti joins.
- Associated payment and delivery filtering.
- Cumulative dataset integration.
- Versioned Parquet snapshots.
- Atomic checkpoint replacement.
- Financial reconciliation before checkpoint advancement.

## First Batch Results

| Dataset | Before | New | After |
|---|---:|---:|---:|
| Orders | 99200 | 5000 | 104200 |
| Payments | 95200 | 4750 | 99950 |
| Deliveries | 89950 | 4500 | 94450 |

Total new records: 14250.
Rejected incremental records: 0.
Financial reconciliation: 4/4 PASS.

## Financial Results

| Metric | Before | Incremental | After |
|---|---:|---:|---:|
| Gross sales | 3661254564.76 | 184674930.94 | 3845929495.70 |
| Discount | 364646961.58 | 18306260.97 | 382953222.55 |
| Net sales | 3296607603.18 | 166368669.97 | 3462976273.15 |

## Replay Validation
The same 14250 input records were processed again.

- New records accepted: 0.
- Cumulative order lines: 104200.
- Financial reconciliation: 4/4 PASS.
- Checkpoint and snapshot: unchanged.
- Duplicate order lines introduced: 0.

## Execution

    python src/incremental_processing.py

## Limitations
- Supports insert-only new-order batches.
- Historical updates and late arrivals are unsupported.
- Assumes a single pipeline writer.
- Interrupted-write recovery has not been tested.
- Cumulative integration is recomputed after new inserts.

## Implementation and Reports
- [Incremental Processor](../src/incremental_processing.py)
- [First Run Summary](../data/reports/incremental_first_run_summary.csv)
- [First Run Validation](../data/reports/incremental_first_run_validation.csv)
- [First Run Checkpoint](../data/reports/incremental_first_run_checkpoint.json)
- [Second Run Summary](../data/reports/incremental_second_run_summary.csv)
- [Second Run Validation](../data/reports/incremental_second_run_validation.csv)
- [T08 Validation](../data/reports/t08_investigation.csv)

## Execution Evidence
- [First Run](screenshots/Deekshith/27_Incremental_First_Run.png)
- [Checkpoint](screenshots/Deekshith/28_Watermark_Checkpoint.png)
- [Reconciliation](screenshots/Deekshith/29_Incremental_Reconciliation.png)
- [Replay Execution](screenshots/Deekshith/30_Incremental_Rerun.png)
- [Duplicate Prevention](screenshots/Deekshith/31_Incremental_Duplicate_Prevention.png)
- [T08 Final Validation](screenshots/Deekshith/32_T08_Final_Validation.png)
