# M1 - PySpark Distributed Ingestion

## Contributor

- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Project: QuickCart
- Hackathon: Day 05

## Objective

Implement reusable PySpark ingestion with explicit
source schemas, record count validation and profiling.

## Implementation

- Apache Spark 3.5.3 with Python 3.11.
- Configurable SparkSession using local[2] by default.
- Explicit string schemas for raw data preservation.
- CSV header validation before positional parsing.
- Permissive CSV ingestion with corrupt-record tracking.
- Source file lineage using input_file_name().
- Distributed DataFrame aggregation for profiling.
- Business-key duplicate and missing-value analysis.

## Actual Execution Results

| Dataset | Records | Partitions | Duplicate excess | Missing keys | Result |
|---|---:|---:|---:|---:|---|
| customers | 10020 | 1 | 20 | 0 | PASS |
| products | 1010 | 1 | 10 | 0 | PASS |
| orders | 100200 | 2 | 200 | 0 | PASS |
| payments | 95200 | 2 | 0 | 0 | PASS |
| deliveries | 90000 | 2 | 0 | 0 | PASS |

- Total source records: 296,430
- Duplicate business-key excess: 230
- Dataset count validation: 5/5 PASS
- Overall ingestion result: PASS

## Execution Summary

```text
Spark version: 3.5.3
Spark master: local[2]
Datasets ingested: 5
Total source records: 296,430
Record count checks: 5/5
Elapsed seconds: 4.22
M1 Ingestion Result: PASS
```

## Data Quality Observations

- Duplicate business keys are profiled before cleansing.
- Missing values are reported separately for each column.
- Missing delivery dates may be valid depending on status.
- Malformed values are retained for M2 validation.

## Implementation Files

- [Spark Configuration](../src/spark_utils.py)
- [Source Schemas](../src/schemas.py)
- [Ingestion Module](../src/ingestion.py)

## Execution Reports

- [Ingestion Summary](../data/reports/ingestion_summary.csv)
- [Column Profiling](../data/reports/source_column_profile.csv)
- [Execution Log](../logs/ingestion_execution.log)

## Execution Evidence

- [Spark Ingestion](screenshots/Deekshith/10_Spark_Schema_Validation.png)
- [Source Profiling](screenshots/Deekshith/11_Source_Data_Profiling.png)

## Reproduction

```bash
python src/ingestion.py
```

## Limitations

- Execution uses local Spark rather than a multi-node cluster.
- Expected record counts are specific to the initial batch.
- Business data type validation is performed in M2.
- Duplicate profiling does not yet remove duplicate records.
- Missing values are not automatically classified as invalid.

## Conclusion

M1 ingestion and source count validation completed successfully.
