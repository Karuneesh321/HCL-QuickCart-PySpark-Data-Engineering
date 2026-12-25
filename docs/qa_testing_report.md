# QuickCart – QA and Testing Report

## 1. Testing Objective

To independently validate the accuracy, completeness, consistency and reliability of the QuickCart PySpark ETL pipeline.

## 2. Tools and Technologies

- Python
- PySpark
- Apache Spark
- Parquet
- CSV
- VS Code

## 3. Data Reconciliation (M8)

| Dataset | Source | Accepted | Rejected | Status |
|---|---:|---:|---:|---|
| Customers | 10,020 | 10,000 | 20 | PASS |
| Products | 1,010 | 1,000 | 10 | PASS |
| Orders | 100,200 | 99,200 | 1,000 | PASS |
| Payments | 95,200 | 95,200 | 0 | PASS |
| Deliveries | 90,000 | 89,950 | 50 | PASS |

All source records were successfully reconciled against accepted and rejected records.

## 4. Key Validation Results

| Validation | Result |
|---|---:|
| Duplicate records removed | 230 |
| Remaining duplicate business keys | 0 |
| Integrated order lines | 99,200 |
| Gross sales | 3,661,254,564.76 |
| Total discount | 364,646,961.58 |
| Net sales | 3,296,607,603.18 |
| Active customers | 10,000 |
| Missing order lines after integration | 0 |
| Unexpected order lines after integration | 0 |
| Schema mismatches | 0 |

## 5. Data Quality Exceptions

| Exception | Count |
|---|---:|
| Order lines with missing payments | 5,052 |
| Order lines with missing deliveries | 10,071 |
| Unmatched payment records | 853 |
| Unmatched delivery records | 821 |
| Orders with multiple payments | 201 |

These exceptions were identified and documented during independent validation.

## 6. Testing Summary

| Testing Module | Total | Passed | Failed |
|---|---:|---:|---:|
| Data reconciliation | 5 | 5 | 0 |
| Independent testing | 14 | 14 | 0 |
| Final validation | 9 | 9 | 0 |
| Analytics validation | 4 | 4 | 0 |
| **Total** | **32** | **32** | **0** |

**Executed test pass rate: 100%**

## 7. Challenges and Solutions

- Incorrect SPARK_HOME configuration: Corrected the Spark installation path.
- Windows Hadoop native library error: Used RawLocalFileSystem configuration.
- Parquet partition path errors: Corrected file path handling.
- Data duplication and join inflation risks: Validated business keys, record counts and revenue preservation.

## 8. Testing Evidence

The QA scripts are available in the `src` directory, and generated CSV reports are available in `data/reports`.

## 9. Conclusion

All 32 executed QA checks passed successfully. Record reconciliation, duplicate removal, revenue preservation, schema consistency and independent analytics calculations were validated.

Direct comparison with the analytics engineer's actual outputs and final dashboard validation remain pending.