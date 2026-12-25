# Day 05 - Individual Contribution Report

## Student Details
- Name: Deekshith R
- Project: QuickCart
- Role: Acting Team Lead and Lead PySpark ETL Engineer
- Branch: feature/pyspark-etl-pipeline

## Assigned Responsibilities
- Synthetic dataset generation.
- M1: Distributed ingestion.
- M2: Data cleansing and validation.
- M3: Multi-source integration.
- M6: Partitioned Parquet storage.
- M9: Configurable and repeatable ETL pipeline.
- A2: Watermark-based incremental processing.
- T03: Join multiplication investigation.
- T06: Malformed and null data investigation.
- T08: Rerun duplicate prevention.

## Technical Contributions
- Generated 310680 base and incremental source records.
- Introduced controlled data quality scenarios.
- Implemented explicit PySpark source schemas.
- Developed typed cleansing and quarantine processing.
- Implemented cardinality-safe multi-source joins.
- Developed partitioned Parquet storage and readback.
- Built configurable execution and logging framework.
- Implemented incremental snapshots and checkpointing.
- Verified full-refresh and incremental rerun safety.
- Prepared technical reports and execution evidence.

## Team Contributions
- Established the common source data structure.
- Shared validated datasets for downstream modules.
- Coordinated ETL dependencies and task allocation.
- Maintained independent feature-branch development.
- Provided reconciled data for analytics and dashboards.

## Measurable Achievements

| Metric | Result |
|---|---:|
| Total generated source records | 310680 |
| Base source records | 296430 |
| Cleaned base records | 295350 |
| Quarantined base records | 1080 |
| Base valid order lines | 99200 |
| Incremental records accepted | 14250 |
| Cumulative valid order lines | 104200 |
| Base net sales INR | 3296607603.18 |
| Cumulative net sales INR | 3462976273.15 |
| Full-refresh validation | 16/16 PASS |
| Incremental replay new records | 0 |

## Repository
https://github.com/Karuneesh321/HCL-QuickCart-PySpark-Data-Engineering

## Contribution Branch
https://github.com/Karuneesh321/HCL-QuickCart-PySpark-Data-Engineering/tree/feature/pyspark-etl-pipeline

## Conclusion
Implemented and validated the assigned ETL missions,
incremental processing extension and troubleshooting
investigations using PySpark and Parquet.
