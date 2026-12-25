# M2 - PySpark Data Cleansing

## Contributor
- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Hackathon: Day 05

## Objective
Validate, normalize and cleanse all five source datasets
while preserving rejected records for auditing.

## Technical Implementation
- PySpark DataFrame transformations.
- Explicit type conversion using try_cast.
- Mandatory field and business-key validation.
- Numerical and date validation.
- Customer and product reference validation.
- Window-based duplicate resolution.
- Multiple rejection reasons per record.
- Raw record preservation and source lineage.
- Cleaned and rejected Parquet storage.

## Actual Execution Results

| Dataset | Source | Cleaned | Rejected | Duplicate rejections | Status |
|---|---:|---:|---:|---:|---|
| customers | 10020 | 10000 | 20 | 20 | PASS |
| products | 1010 | 1000 | 10 | 10 | PASS |
| orders | 100200 | 99200 | 1000 | 200 | PASS |
| payments | 95200 | 95200 | 0 | 0 | PASS |
| deliveries | 90000 | 89950 | 50 | 0 | PASS |

- Total source records: 296,430
- Total cleaned records: 295,350
- Total rejected records: 1,080
- Data retention: 99.64%
- Rejection rate: 0.36%
- Reconciliation checks: 5/5 PASS

## Rejection Reason Analysis

| Dataset | Rejection reason | Affected records |
|---|---|---:|
| customers | DUPLICATE_BUSINESS_KEY | 20 |
| products | DUPLICATE_BUSINESS_KEY | 10 |
| orders | DUPLICATE_BUSINESS_KEY | 200 |
| orders | INVALID_CHANNEL | 100 |
| orders | INVALID_DISCOUNT | 301 |
| orders | INVALID_ORDER_DATE | 100 |
| orders | INVALID_QUANTITY | 100 |
| orders | INVALID_UNIT_PRICE | 100 |
| orders | MISSING_CUSTOMER_ID | 100 |
| orders | UNMATCHED_CUSTOMER_ID | 101 |
| orders | UNMATCHED_PRODUCT_ID | 100 |
| deliveries | INVALID_DELIVERY_CHRONOLOGY | 50 |

Reason counts can overlap because a record may violate
more than one validation rule.

## Business Decisions
- Original raw datasets remain unchanged.
- Invalid order master references are quarantined.
- Multiple payment attempts remain valid.
- Unmatched payment and delivery references are retained.
- Status-dependent missing delivery dates are permitted.
- Duplicate resolution prefers valid records.

## Execution Log

```text
source_records: 296,430
clean_records: 295,350
rejected_records: 1,080
duplicate_rejections: 230
Reconciliation checks: 5/5 PASS
Elapsed seconds: 8.99
M2 Cleansing Result: PASS
```

## Implementation and Reports
- [Cleansing Module](../src/cleansing.py)
- [Cleansing Summary](../data/reports/cleansing_summary.csv)
- [Rejection Reasons](../data/reports/rejection_reason_summary.csv)
- [Execution Log](../logs/cleansing_execution.log)

## Execution Evidence
- [Cleaned Counts](screenshots/Deekshith/12_Cleaned_Dataset_Counts.png)
- [Rejected Records](screenshots/Deekshith/13_Rejected_Records.png)
- [Quality Summary](screenshots/Deekshith/14_Data_Quality_Summary.png)

## Reproduction
```bash
python src/cleansing.py
```

## Limitations
- Local Spark execution is not a cluster benchmark.
- Record retention does not independently prove every
  business validation rule is correct.
- Integration-level reconciliation is performed in M3.

## Conclusion
M2 cleansing and record-count reconciliation passed.
