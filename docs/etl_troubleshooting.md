# QuickCart - ETL Troubleshooting Investigations

Contributor: Deekshith R

## T06 - Malformed and Null Data

### Problem
Source orders contain malformed dates and missing
customer identifiers. These records can cause
incorrect analytics and failed reference joins.

### Root Cause
Invalid and incomplete source values were deliberately
introduced during synthetic dataset generation.

### Investigation
Raw orders were independently profiled using PySpark
date parsing and mandatory field checks.

### Resolution
- Preserve raw values during ingestion.
- Use try_cast for safe date conversion.
- Validate mandatory customer identifiers.
- Quarantine invalid records with explicit reasons.
- Verify cleaned and rejected records independently.

### Before and After Results

| Check | Before | After | Quarantined | Result |
|---|---:|---:|---:|---|
| Malformed or missing order dates | 100 | 0 | 100 | PASS |
| Missing customer IDs | 100 | 0 | 100 | PASS |

### Final Result
T06 investigation: 2/2 PASS.

### Evidence
- [Before Correction](screenshots/Deekshith/25_Malformed_Data_Before.png)
- [After Correction](screenshots/Deekshith/26_Malformed_Data_After.png)
- [Investigation Script](../src/investigate_t06.py)
- [Execution Report](../data/reports/t06_investigation.csv)
- [Execution Log](../logs/t06_investigation.log)

---

## T03 - Join Multiplication

### Problem
Directly joining orders with individual payment attempts
increases the number of order lines and inflates revenue.

### Root Cause
The orders and payments datasets have different grains.
Multiple payment attempts may exist for a single order,
creating a one-to-many join relationship.

### Investigation
A direct left join was executed between cleaned orders
and individual payment records. Its record count and
net sales were compared against the original orders.

### Before Correction
- Original order lines: 99,200
- Incorrect joined rows: 99,399
- Additional rows: 199
- Original net sales: 3,296,607,603.18
- Incorrect net sales: 3,303,566,037.26
- Revenue inflation: 6,958,434.08

### Resolution
- Aggregate payments by order_id before joining.
- Summarize delivery records at order level.
- Preserve the original order-line grain.
- Independently validate record counts and sales totals.

### Before and After Results

| Metric | Baseline | Before | After | Result |
|---|---:|---:|---:|---|
| Order lines | 99200 | 99399 | 99200 | PASS |
| Net sales | 3296607603.18 | 3303566037.26 | 3296607603.18 | PASS |
| Additional rows | 0 | 199 | 0 | PASS |
| Revenue inflation | 0 | 6958434.08 | 0 | PASS |

### Final Result
T03 automated investigation checks: 2/2 PASS.
Record multiplication and revenue inflation eliminated.

### Evidence
- [Before Correction](screenshots/Deekshith/17_Row_Multiplication_Before.png)
- [After Correction](screenshots/Deekshith/18_Row_Multiplication_After.png)
- [Investigation Script](../src/investigate_t03.py)
- [Investigation Report](../data/reports/t03_investigation.csv)
- [Execution Log](../logs/t03_investigation.log)

---

## T08 - Duplicate Records During Pipeline Reruns

### Problem
Repeated pipeline execution can introduce duplicate
records if generated datasets are appended repeatedly.

### Potential Root Cause
Append-based writes without business-key deduplication
or previously processed record tracking.

### Full-Refresh Resolution
- Use overwrite mode for generated datasets.
- Enforce business-key uniqueness during cleansing.
- Validate integrated order-line uniqueness.
- Compare record counts and financial totals.
- Independently compare all generated datasets.

### Actual Full-Refresh Results

| Metric | Baseline | Rerun | Result |
|---|---:|---:|---|
| Order lines | 99200 | 99200 | PASS |
| Unique order lines | 99200 | 99200 | PASS |
| Net sales | 3296607603.18 | 3296607603.18 | PASS |
| Missing records | 0 | 0 | PASS |
| Additional records | 0 | 0 | PASS |
| Dataset comparisons | 16 | 16 | PASS |

### Observation
Spark overwrite mode regenerated 105 Parquet files
with different physical filenames. Independent logical
comparison confirmed that the datasets were unchanged.

### Evidence
- [Full Refresh Validation](screenshots/Deekshith/24_Full_Refresh_Validation.png)
- [Validation Report](../data/reports/full_refresh_validation.csv)
- [Validation Script](../src/verify_full_refresh.py)

### Status
Full-refresh rerun validation: 16/16 PASS.
Incremental rerun validation remains pending.

### Incremental Replay Investigation

The same incremental batch containing 14250 records
was deliberately processed twice.

| Metric | First Run | Second Run |
|---|---:|---:|
| New orders | 5000 | 0 |
| New payments | 4750 | 0 |
| New deliveries | 4500 | 0 |
| Cumulative order lines | 104200 | 104200 |
| Net sales | 3462976273.15 | 3462976273.15 |

### Before and After Comparison
A naive append would produce 109200 order lines,
including 5000 repeated order lines.

This is a calculated counterfactual, not an executed
faulty pipeline.

The implemented watermark and business-key filtering
preserved 104200 order lines with no new duplicates.

### Resolution
- Watermark-based order selection.
- Business-key anti joins.
- Versioned cumulative snapshots.
- Checkpoint advancement after validation.
- No-op processing when no eligible records exist.

### Final Status
- Full-refresh validation: 16/16 PASS.
- Incremental financial validation: 4/4 PASS.
- Replay financial validation: 4/4 PASS.
- Checkpoint equality: PASS.

### Evidence
- [Replay Evidence](screenshots/Deekshith/30_Incremental_Rerun.png)
- [Duplicate Prevention](screenshots/Deekshith/31_Incremental_Duplicate_Prevention.png)
- [Final T08 Report](../data/reports/t08_investigation.csv)
