from pyspark.sql import SparkSession
import csv
import os
import pyspark
from pathlib import Path

# Fix SPARK_HOME automatically
os.environ["SPARK_HOME"] = str(
    Path(pyspark.__file__).parent
)

# Create Spark session
spark = (
    SparkSession.builder
    .appName("QuickCart-M8-Reconciliation")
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

# Project root directory
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Read individual Parquet files
def read_parquet(folder):
    files = sorted(Path(folder).rglob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            f"No Parquet files found in {folder}"
        )

    return spark.read.parquet(
        *[f.resolve().as_uri() for f in files]
    )


datasets = [
    "customers",
    "products",
    "orders",
    "payments",
    "deliveries"
]

results = []

print("\n===== DATA RECONCILIATION =====\n")

try:
    for dataset in datasets:

        print(f"\nProcessing {dataset}...")

        # Read source CSV
        source = spark.read.option(
            "header", True
        ).csv(
            (DATA / "raw" / f"{dataset}.csv").as_uri()
        )

        # Read accepted records
        clean = read_parquet(
            DATA / "cleaned" / dataset
        )

        # Read rejected records
        rejected = read_parquet(
            DATA / "rejected" / dataset
        )

        # Calculate record counts
        source_count = source.count()
        clean_count = clean.count()
        rejected_count = rejected.count()

        # Reconciliation check
        difference = source_count - (
            clean_count + rejected_count
        )

        status = "PASS" if difference == 0 else "FAIL"

        results.append([
            dataset,
            source_count,
            clean_count,
            rejected_count,
            difference,
            status
        ])

        print(f"Source records   : {source_count}")
        print(f"Accepted records : {clean_count}")
        print(f"Rejected records : {rejected_count}")
        print(f"Difference       : {difference}")
        print(f"Status           : {status}")

    # Generate reconciliation report
    report = (
        DATA / "reports" /
        "qa_reconciliation_report.csv"
    )

    report.parent.mkdir(
        parents=True, exist_ok=True
    )

    with report.open("w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "dataset",
            "source_count",
            "accepted_count",
            "rejected_count",
            "difference",
            "status"
        ])

        writer.writerows(results)

    print("\n===== RECONCILIATION SUMMARY =====")

    passed = sum(
        1 for row in results if row[-1] == "PASS"
    )

    print(f"Total datasets : {len(results)}")
    print(f"Passed         : {passed}")
    print(f"Failed         : {len(results) - passed}")

    print("\nReport generated successfully:")
    print(report)

except Exception as e:
    print("\nRECONCILIATION ERROR:")
    print(str(e))
    raise

finally:
    spark.stop()