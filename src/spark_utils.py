import os
from pathlib import Path
from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
CLEANED_DIR = ROOT / "data" / "cleaned"
REJECTED_DIR = ROOT / "data" / "rejected"
CURATED_DIR = ROOT / "data" / "curated"
REPORTS_DIR = ROOT / "data" / "reports"
INCREMENTAL_DIR = ROOT / "data" / "incremental"

for directory in (
    CLEANED_DIR, REJECTED_DIR,
    CURATED_DIR, REPORTS_DIR
):
    directory.mkdir(parents=True, exist_ok=True)


def create_spark(app_name="QuickCartETL"):
    spark = (
        SparkSession.builder
        .appName(app_name)
        .master(os.getenv("SPARK_MASTER", "local[2]"))
        .config("spark.sql.shuffle.partitions",
                os.getenv("SPARK_SHUFFLE_PARTITIONS", "8"))
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")
    return spark
