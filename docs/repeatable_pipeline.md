# M9 - Configurable and Repeatable ETL Pipeline

## Contributor
- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Project: QuickCart
- Hackathon: Day 05

## Objective
Provide a configurable single-command ETL workflow
with execution logging, validation and rerun safety.

## Technical Implementation
- JSON-based pipeline configuration.
- Configurable Spark master and shuffle partitions.
- Sequential subprocess-based stage execution.
- Unique execution identifiers.
- Stage-level execution logs.
- Execution duration tracking.
- Fail-fast execution on nonzero return codes.
- CSV execution reports.
- Overwrite-based full-refresh processing.

## Pipeline Stages
1. M1 - Distributed ingestion.
2. M2 - Data cleansing.
3. M3 - Multi-source integration.
4. M6 - Partitioned Parquet storage.

## Execution

    python src/run_pipeline.py --config config/pipeline_config.json

## Configuration
- Spark master: local[2]
- Shuffle partitions: 8
- Configuration: config/pipeline_config.json

## Full-Refresh Validation

| Dataset Group | Checks | Result |
|---|---:|---|
| Cleaned datasets | 5 | PASS |
| Rejected datasets | 5 | PASS |
| Curated datasets | 6 | PASS |
| Total | 16 | PASS |

## Financial and Record Reconciliation

| Metric | Before | After |
|---|---:|---:|
| Order lines | 99200 | 99200 |
| Unique order lines | 99200 | 99200 |
| Gross sales | 3661254564.76 | 3661254564.76 |
| Discount | 364646961.58 | 364646961.58 |
| Net sales | 3296607603.18 | 3296607603.18 |
| Missing rows | 0 | 0 |
| Additional rows | 0 | 0 |

## Independent Validation Method
Previously committed Parquet datasets were extracted
into an isolated temporary directory.

Spark exceptAll comparisons were performed in both
directions for all 16 datasets to detect missing,
additional or changed records.

All 16 logical dataset comparisons passed.

## Implementation and Reports
- [Pipeline Controller](../src/run_pipeline.py)
- [Configuration](../config/pipeline_config.json)
- [Validation Script](../src/verify_full_refresh.py)
- [Execution Report](../data/reports/pipeline_execution_summary.csv)
- [Full Refresh Report](../data/reports/full_refresh_validation.csv)

## Evidence
- [Complete Pipeline](screenshots/Deekshith/22_Complete_Pipeline_Execution.png)
- [Execution Report](screenshots/Deekshith/23_Pipeline_Execution_Report.png)
- [Full Refresh Validation](screenshots/Deekshith/24_Full_Refresh_Validation.png)

## Limitations
- Full refresh regenerates physical Parquet filenames.
- Logical equality does not imply binary file equality.
- Incremental processing is implemented separately.
- Atomic recovery from partial writes is not yet tested.
