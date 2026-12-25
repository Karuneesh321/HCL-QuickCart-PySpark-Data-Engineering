# M6 - Partitioned Parquet Storage

## Contributor
- Name: Deekshith R
- Role: Lead PySpark ETL Engineer
- Project: QuickCart
- Hackathon: Day 05

## Objective
Store integrated sales in an efficient columnar format
with monthly partitioning and validated readback.

## Technical Implementation
- Apache Spark DataFrame API.
- Apache Parquet columnar storage.
- Snappy compression configuration.
- Monthly partitioning using order_month.
- Overwrite mode for repeatable storage.
- Financial reconciliation after readback.
- Monthly partition-level reconciliation.
- Physical partition directory validation.
- Partition pruning using Spark execution plans.

## Storage Locations

Source:
data/curated/integrated_sales/

Partitioned output:
data/curated/sales_partitioned/

The original integrated dataset is preserved to avoid
interrupting downstream team modules.

## Partition Strategy
The order_month column follows YYYY-MM format.
Monthly partitioning supports date-based sales analytics
without requiring daily partition directories.

## Actual Execution Results

| Metric | Result |
|---|---:|
| Total order lines | 99,200 |
| Unique order lines | 99,200 |
| Gross sales | 3,661,254,564.76 |
| Total discount | 364,646,961.58 |
| Net sales | 3,296,607,603.18 |
| December order lines | 6,677 |
| December net sales | 224,975,369.67 |
| Readback validation | 5/5 PASS |
| Monthly reconciliation | PASS |
| Physical partition validation | PASS |
| Partition pruning | Confirmed |
| Execution time | 4.52 seconds |
| M6 result | PASS |

## Partition Pruning Evidence
The formatted Spark physical execution plan contains
PartitionFilters for order_month = 2026-12.

This confirms that Spark applies partition filtering
for the December sales query.

## Limitations
- Execution was performed using local Spark.
- Partition pruning was demonstrated using explain plans.
- No independent performance speedup is claimed.
- Compression was configured as Snappy.

## Implementation and Reports
- [Storage Script](../src/parquet_storage.py)
- [Readback Validation](../data/reports/parquet_validation.csv)
- [Partition Summary](../data/reports/parquet_partition_summary.csv)
- [Execution Log](../logs/parquet_storage.log)

## Execution Evidence
- [Physical Partitions](screenshots/Deekshith/19_Parquet_Partitions.png)
- [Readback Validation](screenshots/Deekshith/20_Parquet_Readback_Validation.png)
- [Partition Pruning](screenshots/Deekshith/21_Partition_Pruning.png)

## Reproduction

    python src/parquet_storage.py

## Conclusion
Partitioned Parquet storage successfully preserved
record counts, unique order lines and financial totals.
