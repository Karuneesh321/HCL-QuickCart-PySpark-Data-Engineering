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
