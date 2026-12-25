import os
import csv
import pyspark
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ["SPARK_HOME"] = str(
    Path(pyspark.__file__).parent
)

spark = (
    SparkSession.builder
    .appName("QuickCart-Final-QA")
    .master("local[2]")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.ui.enabled", "false")
    .config(
        "spark.hadoop.fs.file.impl",
        "org.apache.hadoop.fs.RawLocalFileSystem"
    )
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

results = []


def read_parquet(folder):
    folder = Path(folder).resolve()
    files = sorted(folder.rglob("*.parquet"))

    if not files:
        raise FileNotFoundError(str(folder))

    return spark.read.option(
        "basePath", folder.as_posix()
    ).parquet(
        *[f.as_posix() for f in files]
    )


def test(test_id, description, expected, actual):
    status = "PASS" if expected == actual else "FAIL"

    results.append([
        test_id, description,
        expected, actual, status
    ])

    print(f"\n{test_id}: {description}")
    print(f"Expected: {expected}")
    print(f"Actual  : {actual}")
    print(f"Status  : {status}")


business_keys = {
    "customers": "customer_id",
    "products": "product_id",
    "orders": "order_line_id",
    "payments": "payment_id",
    "deliveries": "delivery_id"
}

try:
    print("\n===== DUPLICATE VALIDATION =====")

    duplicate_report = []

    for i, (dataset, key) in enumerate(
        business_keys.items(), start=1
    ):

        raw = spark.read.option(
            "header", True
        ).csv(
            (DATA / "raw" / f"{dataset}.csv").as_uri()
        )

        clean = read_parquet(
            DATA / "cleaned" / dataset
        )

        raw_duplicates = (
            raw.filter(
                F.col(key).isNotNull()
                & (F.trim(F.col(key)) != "")
            )
            .groupBy(key)
            .count()
            .filter(F.col("count") > 1)
        )

        duplicate_groups = raw_duplicates.count()

        extra_rows = raw_duplicates.select(
            F.sum(F.col("count") - 1)
        ).first()[0] or 0

        clean_duplicates = (
            clean.groupBy(key)
            .count()
            .filter(F.col("count") > 1)
            .count()
        )

        duplicate_report.append([
            dataset,
            key,
            duplicate_groups,
            extra_rows,
            clean_duplicates
        ])

        print(f"\nDataset: {dataset}")
        print(f"Raw duplicate groups: {duplicate_groups}")
        print(f"Extra duplicate rows: {extra_rows}")

        test(
            f"TC{14 + i}",
            f"No duplicate keys in clean {dataset}",
            0,
            clean_duplicates
        )

    print("\n===== PARQUET SCHEMA VALIDATION =====")

    integrated = read_parquet(
        DATA / "curated/integrated_sales"
    )

    partitioned = read_parquet(
        DATA / "curated/sales_partitioned"
    )

    integrated_schema = {
        field.name: field.dataType.simpleString()
        for field in integrated.schema.fields
    }

    partitioned_schema = {
        field.name: field.dataType.simpleString()
        for field in partitioned.schema.fields
    }

    missing_columns = sorted(
        set(integrated_schema)
        - set(partitioned_schema)
    )

    extra_columns = sorted(
        set(partitioned_schema)
        - set(integrated_schema)
        - {"order_month"}
    )

    type_mismatches = [
        name for name in integrated_schema
        if name in partitioned_schema
        and integrated_schema[name]
        != partitioned_schema[name]
    ]

    test(
        "TC20",
        "Missing columns in partitioned Parquet",
        0,
        len(missing_columns)
    )

    test(
        "TC21",
        "Unexpected columns in partitioned Parquet",
        0,
        len(extra_columns)
    )

    test(
        "TC22",
        "Data type mismatches",
        0,
        len(type_mismatches)
    )

    test(
        "TC23",
        "Order month partition column exists",
        True,
        "order_month" in partitioned.columns
    )

    print("Missing columns:", missing_columns)
    print("Extra columns:", extra_columns)
    print("Type mismatches:", type_mismatches)

    reports = DATA / "reports"
    reports.mkdir(parents=True, exist_ok=True)

    with (reports / "qa_duplicate_report.csv").open(
        "w", newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "dataset",
            "business_key",
            "raw_duplicate_groups",
            "extra_duplicate_rows",
            "clean_duplicate_groups"
        ])

        writer.writerows(duplicate_report)

    with (reports / "qa_final_validation.csv").open(
        "w", newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "test_id",
            "description",
            "expected",
            "actual",
            "status"
        ])

        writer.writerows(results)

    passed = sum(
        1 for row in results if row[-1] == "PASS"
    )

    print("\n===== FINAL VALIDATION SUMMARY =====")
    print(f"Total tests: {len(results)}")
    print(f"Passed     : {passed}")
    print(f"Failed     : {len(results) - passed}")

    print("\nReports generated successfully:")
    print("qa_duplicate_report.csv")
    print("qa_final_validation.csv")

finally:
    spark.stop()