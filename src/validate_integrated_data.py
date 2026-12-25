from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("QuickCart-Validation")
    .master("local[*]")
    .getOrCreate()
)

from pathlib import Path

folder = Path("data/curated/integrated_sales")

parquet_files = [
    str(file.resolve())
    for file in folder.glob("*.parquet")
]

df = spark.read.parquet(*parquet_files)

print("========== SALES VALIDATION ==========")

df.select(
    F.count("*").alias("total_records"),
    F.countDistinct("order_line_id").alias("unique_order_lines"),
    F.sum("gross_amount").alias("total_gross_sales"),
    F.sum("discount").alias("total_discount"),
    F.sum("net_sales").alias("total_net_sales")
).show(truncate=False)

print("========== DUPLICATE ORDER LINES ==========")

df.groupBy("order_line_id") \
    .count() \
    .filter(F.col("count") > 1) \
    .show(10, truncate=False)

spark.stop()