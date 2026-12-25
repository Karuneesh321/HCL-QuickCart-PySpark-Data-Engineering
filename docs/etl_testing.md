# QuickCart - Final ETL Testing Report

## Contributor
- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Hackathon: Day 05

## Test Execution Summary

| Test Area | Result |
|---|---|
| PySpark environment | PASS |
| Dataset generation and counts | 8/8 PASS |
| Distributed ingestion | PASS |
| Data cleansing | 5/5 PASS |
| Multi-source integration | 6/6 PASS |
| Parquet readback validation | 5/5 PASS |
| Configurable pipeline execution | 4/4 PASS |
| Full-refresh dataset comparison | 16/16 PASS |
| Incremental financial validation | 4/4 PASS |
| Incremental replay validation | 4/4 PASS |
| Checkpoint equality | PASS |
| T03 join multiplication | 2/2 PASS |
| T06 malformed and null data | 2/2 PASS |

## Base Dataset Reconciliation

| Dataset | Raw | Cleaned | Rejected |
|---|---:|---:|---:|
| Customers | 10020 | 10000 | 20 |
| Products | 1010 | 1000 | 10 |
| Orders | 100200 | 99200 | 1000 |
| Payments | 95200 | 95200 | 0 |
| Deliveries | 90000 | 89950 | 50 |
| Total | 296430 | 295350 | 1080 |

## Financial Reconciliation

| Metric | Base | After Incremental Load |
|---|---:|---:|
| Order lines | 99200 | 104200 |
| Gross sales | 3661254564.76 | 3845929495.70 |
| Discount | 364646961.58 | 382953222.55 |
| Net sales | 3296607603.18 | 3462976273.15 |

## Troubleshooting Results

### T03 - Join Multiplication
- Naive join rows: 99399.
- Corrected join rows: 99200.
- Additional rows eliminated: 199.
- Sales inflation eliminated: INR 6958434.08.

### T06 - Malformed and Null Data
- Invalid order dates: 100 to 0.
- Missing customer identifiers: 100 to 0.
- Invalid records retained in quarantine.

### T08 - Rerun Duplicates
- Full-refresh comparisons: 16/16 PASS.
- Incremental replay new records: 0.
- Financial differences: 0.
- Checkpoint unchanged.

## Test Scope Limitations
- Synthetic datasets and local Spark execution.
- Insert-only incremental processing.
- No concurrent-writer or crash-recovery testing.
- No production-cluster performance claims.

## Independent T08 Report

Checks passed: 9/9.

| Check | Status |
|---|---|
| orders_replay_new_records | PASS |
| payments_replay_new_records | PASS |
| deliveries_replay_new_records | PASS |
| records_unchanged | PASS |
| gross_sales_unchanged | PASS |
| discount_unchanged | PASS |
| net_sales_unchanged | PASS |
| checkpoint_unchanged | PASS |
| watermark_unchanged | PASS |
