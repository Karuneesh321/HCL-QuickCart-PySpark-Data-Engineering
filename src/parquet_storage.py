import time

from pyspark.sql import functions as F

from spark_utils import create_spark, CURATED_DIR
from integration import sales_metrics, write_report

SOURCE_PATH = CURATED_DIR / "integrated_sales"
OUTPUT_PATH = CURATED_DIR / "sales_partitioned"


def write_partitioned_sales(df):
    (
        df.write
        .mode("overwrite")
        .option("compression", "snappy")
        .partitionBy("order_month")
        .parquet(str(OUTPUT_PATH))
    )

    print("Partitioned Parquet: SAVED")
    print("Compression: Snappy")
    print("Partition column: order_month")


def validate_readback(source, readback):
    before = sales_metrics(source)
    after = sales_metrics(readback)

    checks = []

    for metric in before:
        expected = before[metric]
        actual = after[metric]

        checks.append({
            "check": metric,
            "expected": expected,
            "actual": actual,
            "status": (
                "PASS" if expected == actual else "FAIL"
            )
        })

    unique_lines = readback.select(
        "order_line_id"
    ).distinct().count()

    checks.append({
        "check": "unique_order_lines",
        "expected": before["records"],
        "actual": unique_lines,
        "status": (
            "PASS" if unique_lines == before["records"]
            else "FAIL"
        )
    })

    for row in checks:
        print(
            f'{row["check"]}: '
            f'{row["actual"]} - {row["status"]}'
        )

    write_report("parquet_validation.csv", checks)

    assert all(
        row["status"] == "PASS" for row in checks
    ), "Parquet validation failed"

    print("Parquet readback checks: 5/5 PASS")


def analyze_partitions(source, readback):
    def monthly_metrics(df):
        return df.groupBy("order_month").agg(
            F.count("*").alias("order_lines"),
            F.sum("gross_amount").alias("gross_sales"),
            F.sum("discount").alias("discount"),
            F.sum("net_sales").alias("net_sales")
        )

    expected = monthly_metrics(source)
    actual = monthly_metrics(readback)

    assert expected.exceptAll(actual).count() == 0
    assert actual.exceptAll(expected).count() == 0

    monthly = actual.orderBy("order_month")

    print("\nMONTHLY PARTITION SUMMARY")
    monthly.show(20, truncate=False)

    rows = [row.asDict() for row in monthly.collect()]

    write_report("parquet_partition_summary.csv", rows)

    print("Total monthly partitions:", len(rows))
    print("Monthly reconciliation: PASS")

    folders = sorted(
        p.name for p in OUTPUT_PATH.iterdir()
        if p.is_dir() and p.name.startswith("order_month=")
    )

    assert len(folders) == len(rows)

    print("\nPHYSICAL PARTITION DIRECTORIES")

    for folder in folders:
        print(folder)

    print("Physical partition validation: PASS")


def demonstrate_pruning(readback):
    print("\nPARTITION PRUNING DEMONSTRATION")

    filtered = readback.filter(
        F.col("order_month") == "2026-12"
    )

    filtered.explain(mode="formatted")

    print("December order lines:", filtered.count())

    print("December net sales:",
          filtered.agg(F.sum("net_sales")).first()[0])


def main():
    spark = create_spark("QuickCart-M6-Parquet")
    start = time.perf_counter()

    try:
        print("=" * 70)
        print("QUICKCART - M6 PARTITIONED PARQUET")
        print("=" * 70)

        source = spark.read.parquet(str(SOURCE_PATH))

        write_partitioned_sales(source)

        readback = spark.read.parquet(str(OUTPUT_PATH))

        validate_readback(source, readback)

        analyze_partitions(source, readback)

        demonstrate_pruning(readback)

        print("\nElapsed seconds:",
              round(time.perf_counter() - start, 2))

        print("M6 Partitioned Parquet Result: PASS")
        print("=" * 70)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
