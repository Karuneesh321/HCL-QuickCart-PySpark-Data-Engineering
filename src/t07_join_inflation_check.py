
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("QuickCart-T07-Join-Inflation")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

# Read integrated order-line fact
folder = Path("data/curated/integrated_sales")
parquet_files = [str(f.resolve()) for f in folder.glob("*.parquet")]

if not parquet_files:
    raise FileNotFoundError("Integrated Parquet files not found.")

sales = spark.read.parquet(*parquet_files)

# Read raw order-level payment and delivery records
payments = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("data/raw/payments.csv")
)

deliveries = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("data/raw/deliveries.csv")
)

print("\n========== BASELINE SALES ==========")

sales.agg(
    F.count("*").alias("order_lines"),
    F.sum("net_sales").alias("baseline_net_sales")
).show(truncate=False)

# T07: Unsafe direct joins
unsafe = (
    sales
    .join(payments, on="order_id", how="left")
    .join(deliveries, on="order_id", how="left")
)

print("\n========== UNSAFE JOIN RESULT ==========")

unsafe.agg(
    F.count("*").alias("joined_rows"),
    F.sum("net_sales").alias("inflated_net_sales")
).show(truncate=False)

# Correct approach: aggregate each order-level dataset first
payments_by_order = (
    payments.groupBy("order_id")
    .agg(
        F.count("*").alias("payment_record_count"),
        F.sum("payment_amount").alias("total_payment_amount")
    )
)

deliveries_by_order = (
    deliveries.groupBy("order_id")
    .agg(
        F.count("*").alias("delivery_record_count")
    )
)

# Join one-row-per-order summaries to order-line sales
safe = (
    sales
    .join(payments_by_order, on="order_id", how="left")
    .join(deliveries_by_order, on="order_id", how="left")
)

print("\n========== SAFE JOIN RESULT ==========")

safe.agg(
    F.count("*").alias("joined_rows"),
    F.countDistinct("order_line_id").alias("unique_order_lines"),
    F.sum("net_sales").alias("safe_net_sales")
).show(truncate=False)

print("\n========== T07 VALIDATION ==========")

baseline = sales.agg(F.sum("net_sales")).first()[0]
safe_total = safe.agg(F.sum("net_sales")).first()[0]
safe_count = safe.count()
original_count = sales.count()

print("Original rows:", original_count)
print("Safe joined rows:", safe_count)
print("Baseline net sales:", baseline)
print("Safe joined net sales:", safe_total)
print("Revenue preserved:", baseline == safe_total)
print("Row count preserved:", original_count == safe_count)

spark.stop()
