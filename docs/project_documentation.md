# QuickCart – PySpark Data Engineering Pipeline

## 1. Problem Statement

QuickCart requires a scalable data engineering solution to process large volumes of customer, product, order, payment and delivery data. The system must ensure data quality, efficient processing, accurate business analytics and reliable reporting.

## 2. Project Objectives

- Implement distributed data ingestion using PySpark.
- Clean and integrate multiple datasets.
- Store processed data in partitioned Parquet format.
- Generate business insights using advanced transformations and window functions.
- Support incremental processing and performance optimisation.
- Ensure data accuracy through independent testing and reconciliation.

## 3. Tools and Technologies

- Python
- Apache Spark and PySpark
- Spark SQL
- Apache Parquet
- CSV and JSON
- VS Code
- Git and GitHub

## 4. Team Responsibilities

| Team Member | Role | Responsibilities |
|---|---|---|
| Deekshith | Lead ETL Engineer | Ingestion, cleansing, integration, storage and incremental processing |
| Prajana BR | Performance Engineer | Cache optimisation, benchmarking and join performance |
| Ankith | Analytics Engineer | Advanced transformations, window functions and business analytics |
| Khushi | QA and Reconciliation Engineer | Reconciliation, independent testing, architecture and documentation |
| Karunesh | Dashboard Engineer | Dashboard development, reporting and visualisation |

## 5. Project Modules

| Module | Description |
|---|---|
| M1 | Distributed data ingestion |
| M2 | Data quality and cleansing |
| M3 | Multi-source integration |
| M4 | Advanced transformations |
| M5 | Window functions |
| M6 | Partitioned Parquet storage |
| M7 | Performance investigation |
| M8 | Data reconciliation |
| M9 | Repeatable ETL pipeline |
| A2 | Incremental processing with watermark |
| A4 | Cache and persist optimisation |

## 6. System Architecture

The pipeline processes raw CSV datasets through ingestion, cleansing, integration, Parquet storage, analytics and reporting.

Refer to [Architecture Diagram](architecture.md) for the detailed workflow.

## 7. QA Implementation

The following independent QA modules were developed:

- `src/reconciliation.py` – Source, accepted and rejected record reconciliation.
- `src/independent_testing.py` – Integration, revenue and data integrity testing.
- `src/final_validation.py` – Duplicate, schema and partition validation.
- `src/analytics_validation.py` – Independent analytics reference calculations.

## 8. Results Achieved

- Successfully reconciled all five datasets.
- Validated 99,200 integrated order lines.
- Confirmed removal of 230 excess duplicate records.
- Verified net sales of 3,296,607,603.18.
- Confirmed zero remaining duplicate business keys.
- Validated latest-order coverage for 10,000 active customers.
- Successfully passed all 32 executed QA checks.

## 9. Testing and Validation

Detailed testing evidence is available in:

- [QA Testing Report](qa_testing_report.md)
- `data/reports/qa_reconciliation_report.csv`
- `data/reports/qa_testing_report.csv`
- `data/reports/qa_payment_investigation.csv`
- `data/reports/qa_duplicate_report.csv`
- `data/reports/qa_final_validation.csv`
- `data/reports/qa_analytics_validation.csv`

## 10. Future Enhancements

- Automated QA execution using CI/CD.
- Real-time data quality monitoring.
- Cloud-based distributed processing.
- Automated anomaly detection.
- Continuous dashboard validation.

## 11. Conclusion

The QuickCart project demonstrates a scalable PySpark data engineering workflow. Independent QA checks confirmed record integrity, revenue preservation, duplicate removal and schema consistency.

Final team integration, direct analytics output comparison, performance review and dashboard validation are subject to completion and verification.

## 12. GitHub Repository

https://github.com/Karuneesh321/HCL-QuickCart-PySpark-Data-Engineering
