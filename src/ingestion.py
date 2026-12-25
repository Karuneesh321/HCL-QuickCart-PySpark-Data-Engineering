import csv
import logging
import time

from pyspark.sql import functions as F

from spark_utils import (
    create_spark, RAW_DIR, REPORTS_DIR
)

from schemas import (
    RAW_SCHEMAS, SOURCE_COLUMNS,
    BUSINESS_KEYS, EXPECTED_COUNTS
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("QuickCartIngestion")


def read_source(spark, name, source_dir=RAW_DIR):
    path = source_dir / f"{name}.csv"

    if not path.is_file():
        raise FileNotFoundError(path)

    # Validate header order before applying positional schema.
    with path.open(encoding="utf-8", newline="") as f:
        actual_header = next(csv.reader(f))

    if actual_header != SOURCE_COLUMNS[name]:
        raise ValueError(
            f"Schema mismatch for {name}: {actual_header}"
        )

    schema = RAW_SCHEMAS[name].add(
        "_corrupt_record", "string", True
    )

    return (
        spark.read
        .option("header", "true")
        .option("mode", "PERMISSIVE")
        .option("columnNameOfCorruptRecord",
                "_corrupt_record")
        .schema(schema)
        .csv(str(path))
        .withColumn("source_file", F.input_file_name())
    )


def load_sources(spark, source_dir=RAW_DIR):
    return {
        name: read_source(spark, name, source_dir)
        for name in SOURCE_COLUMNS
    }


def is_missing(column):
    return (
        F.col(column).isNull()
        | (F.trim(F.col(column)) == "")
    )


def profile_source(name, df):
    key = BUSINESS_KEYS[name]

    expressions = [
        F.count("*").alias("total_records"),
        F.countDistinct(
            F.when(~is_missing(key), F.col(key))
        ).alias("distinct_business_keys"),
        F.sum(
            F.when(is_missing(key), 1).otherwise(0)
        ).alias("missing_business_keys"),
        F.sum(
            F.when(
                F.col("_corrupt_record").isNotNull(), 1
            ).otherwise(0)
        ).alias("corrupt_records")
    ]

    for column in SOURCE_COLUMNS[name]:
        expressions.append(
            F.sum(
                F.when(is_missing(column), 1).otherwise(0)
            ).alias(f"missing_{column}")
        )

    result = df.agg(*expressions).first().asDict()

    total = result["total_records"]
    missing = result["missing_business_keys"] or 0
    distinct = result["distinct_business_keys"]

    duplicate_excess = total - missing - distinct

    summary = {
        "dataset": name,
        "expected_records": EXPECTED_COUNTS[name],
        "actual_records": total,
        "source_columns": len(SOURCE_COLUMNS[name]),
        "spark_partitions": df.rdd.getNumPartitions(),
        "distinct_business_keys": distinct,
        "missing_business_keys": missing,
        "duplicate_key_excess": duplicate_excess,
        "corrupt_records": result["corrupt_records"] or 0,
        "count_status": (
            "PASS" if total == EXPECTED_COUNTS[name]
            else "FAIL"
        )
    }

    column_profiles = []

    for column in SOURCE_COLUMNS[name]:
        null_count = result[f"missing_{column}"] or 0

        column_profiles.append({
            "dataset": name,
            "column": column,
            "missing_count": null_count,
            "missing_percentage": round(
                null_count * 100 / total, 4
            ) if total else 0
        })

    return summary, column_profiles


def write_report(filename, rows):
    path = REPORTS_DIR / filename

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)

    logger.info("Report saved: %s", path)


def main():
    start = time.perf_counter()
    spark = create_spark("QuickCart-M1-Ingestion")

    summaries = []
    profiles = []

    try:
        print("\n" + "=" * 90)
        print("QUICKCART - M1 DISTRIBUTED INGESTION")
        print("=" * 90)

        print("Spark version:", spark.version)
        print("Spark master:", spark.sparkContext.master)

        sources = load_sources(spark)

        for name, df in sources.items():
            logger.info("Profiling dataset: %s", name)

            summary, column_profiles = profile_source(
                name, df
            )

            summaries.append(summary)
            profiles.extend(column_profiles)

            print(
                f"{name:12} "
                f"Rows={summary['actual_records']:>8,} "
                f"Partitions={summary['spark_partitions']:>3} "
                f"Duplicates={summary['duplicate_key_excess']:>4} "
                f"Missing keys={summary['missing_business_keys']:>4} "
                f"{summary['count_status']}"
            )

        write_report(
            "ingestion_summary.csv", summaries
        )

        write_report(
            "source_column_profile.csv", profiles
        )

        total = sum(
            row["actual_records"] for row in summaries
        )

        passed = sum(
            row["count_status"] == "PASS"
            for row in summaries
        )

        print("\n" + "-" * 90)
        print("Datasets ingested:", len(summaries))
        print(f"Total source records: {total:,}")
        print(f"Record count checks: {passed}/5")
        print(
            "Elapsed seconds:",
            round(time.perf_counter() - start, 2)
        )

        assert passed == 5, "Source count validation failed"

        print("M1 Ingestion Result: PASS")
        print("=" * 90)

        print("\nORDERS SOURCE SCHEMA")
        sources["orders"].printSchema()

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
