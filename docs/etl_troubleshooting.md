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
