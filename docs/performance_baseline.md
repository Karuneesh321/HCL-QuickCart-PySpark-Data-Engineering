# QuickCart – Spark Performance Baseline and Optimization Report

## 1. Environment

- Python: 3.14.10
- PySpark: 4.2.0
- Java: 17.0.12
- Spark Master: `local[2]`
- Shuffle Partitions: 8
- Storage Format: Parquet

## 2. Initial Performance Benchmark Results

| Operation | Records | Execution Time |
|---|---:|---:|
| Payment Aggregation | 94,901 | 3.164 seconds |
| Delivery Aggregation and Window | 89,851 | 2.556 seconds |

## 3. Performance Observations

1. Payment aggregation uses HashAggregate and Exchange operations.
2. Delivery processing uses sorting, window functions, and BroadcastHashJoin.
3. Shuffle operations are present in both aggregation execution plans.
4. Delivery processing performs separate scans for window processing and record counting.
5. Shuffle operations and repeated dataset scans are potential optimization areas.

## 4. Cache and Persist Benchmark

Caching was tested on the payments DataFrame using `MEMORY_AND_DISK` persistence.

### Benchmark Results

| Measurement | Execution Time |
|---|---:|
| Uncached Trial 1 | 0.419 seconds |
| Uncached Trial 2 | 0.452 seconds |
| Uncached Trial 3 | 0.387 seconds |
| Average Uncached Execution | 0.419 seconds |
| Cache Warm-up | 1.080 seconds |
| Cached Trial 1 | 0.516 seconds |
| Cached Trial 2 | 0.390 seconds |
| Cached Trial 3 | 0.331 seconds |
| Average Cached Execution | 0.412 seconds |
| Performance Improvement | 1.58% |

### Cache Performance Observations

1. Tested MEMORY_AND_DISK persistence on the payments DataFrame.
2. Cached and uncached aggregation results were identical.
3. Cached execution achieved a 1.58% improvement in average repeated aggregation time.
4. Cache warm-up required 1.080 seconds.
5. The improvement was small and does not justify caching for this isolated workload.

### Cache Optimization Conclusion

Caching should be applied selectively when DataFrames are reused across multiple expensive operations. Cache warm-up and storage overhead should be considered before applying persistence.

## 5. T05 – Slow Join Investigation

Four join operations were benchmarked using repeated execution trials.

### Before Optimization

| Join Operation | Average Execution Time |
|---|---:|
| Orders + Customers | 0.515 seconds |
| Orders + Products | 0.420 seconds |
| Orders + Payments | 0.652 seconds |
| Orders + Deliveries | 0.906 seconds |

### Investigation Findings

1. Orders + Deliveries was the slowest join operation.
2. The delivery execution plan contained window processing, sorting, aggregation, and additional joins.
3. Separate delivery dataset scans were performed for latest-delivery selection and record counting.
4. Spark already selected BroadcastHashJoin for the relevant joins, so additional broadcast hints were unnecessary.

## 6. T05 – Join Optimization Implementation

The `summarize_deliveries()` function in `src/integration.py` was optimized.

### Changes Implemented

1. Combined delivery record counting and latest-delivery selection using window functions.
2. Removed the separate groupBy aggregation used for delivery record counting.
3. Removed the additional join previously required to combine delivery counts with the latest delivery record.
4. Reduced repeated delivery dataset scanning.
5. Preserved the existing output columns and delivery selection logic.

## 7. Optimized Performance Benchmark Results

| Join Operation | Average Execution Time |
|---|---:|
| Orders + Customers | 0.382 seconds |
| Orders + Products | 0.285 seconds |
| Orders + Payments | 0.601 seconds |
| Orders + Deliveries | 0.642 seconds |

### Before and After Comparison

| Metric | Before | After |
|---|---:|---:|
| Orders + Deliveries | 0.906 sec | 0.642 sec |

**Delivery Join Performance Improvement:**

Approximately 29.1%.

The optimized delivery join reduced execution time from 0.906 seconds to 0.642 seconds in the observed benchmark.

## 8. Correctness and Integration Validation

After implementing the optimization, the integration pipeline was executed again.

| Validation Check | Expected | Actual | Result |
|---|---:|---:|---|
| Order-line Count | 99,200 | 99,200 | PASS |
| Unique Order Lines | 99,200 | 99,200 | PASS |
| Gross Sales | 3,661,254,564.76 | 3,661,254,564.76 | PASS |
| Discount | 364,646,961.58 | 364,646,961.58 | PASS |
| Net Sales | 3,296,607,603.18 | 3,296,607,603.18 | PASS |
| Missing Master References | 0 | 0 | PASS |

**Integration Validation: 6/6 checks passed.**

Additional reconciliation results:

- Orders missing payments: 5,052
- Orders missing deliveries: 10,071
- Unmatched payment records: 853
- Unmatched delivery records: 821

The optimized pipeline preserved the expected order-line count and financial totals.

## 9. Final Performance Investigation Summary

1. Payment aggregation involves HashAggregate and Exchange operations.
2. Delivery aggregation involves sorting, window functions, and shuffle operations.
3. Caching provided a marginal improvement of 1.58% for the tested workload.
4. The delivery join was identified as the slowest join operation.
5. Window-based optimization reduced delivery join execution time by approximately 29.1%.
6. Integration validation confirmed that the optimized output preserved data correctness.
7. Execution plans and repeated benchmark trials were used to evaluate performance.

## 10. Final Conclusion

The Spark performance investigation focused on execution-plan analysis, selective caching, and slow join optimization.

The cache experiment showed that caching does not always provide significant performance benefits. Therefore, persistence should be applied selectively based on DataFrame reuse and workload characteristics.

The T05 delivery join optimization reduced the observed execution time by approximately 29.1% by combining window-based record counting and latest-delivery selection.

All six integration validation checks passed, confirming that the optimization maintained the expected record count and financial totals.

This work demonstrates how Spark execution-plan analysis, performance benchmarking, and targeted optimization can improve ETL performance while maintaining data accuracy and consistency.
