
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

spark = (
    SparkSession.builder
    .appName("QuickCart-M4-Advanced-Analytics")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

# Read Parquet files directly to avoid the Windows directory-listing issue
folder = Path("data/curated/integrated_sales")
files = [str(f.resolve()) for f in folder.glob("*.parquet")]

if not files:
    raise FileNotFoundError("Integrated Parquet files not found.")

df = spark.read.parquet(*files)

# M4: Advanced sales transformations
sales = (
    df
    .withColumn(
        "gross_amount",
        (F.col("quantity") * F.col("unit_price")).cast("decimal(18,2)")
    )
    .withColumn(
        "discount_amount",
        F.col("discount").cast("decimal(18,2)")
    )
    .withColumn(
        "net_sales",
        (F.col("gross_amount") - F.col("discount_amount"))
        .cast("decimal(18,2)")
    )
)

print("\n========== DAILY NET SALES ==========")
daily_sales = (
    sales.groupBy("order_date")
    .agg(
        F.sum("net_sales").alias("daily_net_sales"),
        F.countDistinct("order_id").alias("order_count")
    )
    .orderBy("order_date")
)
daily_sales.show(10, truncate=False)

print("\n========== MONTHLY NET SALES ==========")
monthly_sales = (
    sales.groupBy("order_month")
    .agg(
        F.sum("net_sales").alias("monthly_net_sales"),
        F.countDistinct("order_id").alias("order_count")
    )
    .orderBy("order_month")
)
monthly_sales.show(20, truncate=False)

print("\n========== CATEGORY REVENUE ==========")
category_revenue = (
    sales.groupBy("category")
    .agg(F.sum("net_sales").alias("total_net_sales"))
    .orderBy(F.desc("total_net_sales"))
)
category_revenue.show(truncate=False)

print("\n========== CHANNEL REVENUE ==========")
channel_revenue = (
    sales.groupBy("channel")
    .agg(F.sum("net_sales").alias("total_net_sales"))
    .orderBy(F.desc("total_net_sales"))
)
channel_revenue.show(truncate=False)

print("\n========== CUSTOMER SUMMARY ==========")
customer_summary = (
    sales.groupBy("customer_id", "customer_name")
    .agg(
        F.countDistinct("order_id").alias("order_count"),
        F.sum("net_sales").alias("total_spend"),
        F.max("order_date").alias("latest_order_date")
    )
    .orderBy(F.desc("total_spend"))
)
customer_summary.show(10, truncate=False)

print("\n========== DELIVERY DURATION SUMMARY ==========")

# Delivery information is order-level; deduplicate before aggregation
delivery_data = (
    sales.select(
        "order_id",
        "delivery_status",
        "delivery_duration_days"
    )
    .dropDuplicates(["order_id"])
)

delivery_summary = (
    delivery_data.groupBy("delivery_status")
    .agg(
        F.count("*").alias("order_count"),
        F.avg("delivery_duration_days").alias("average_delivery_days")
    )
    .orderBy("delivery_status")
)
delivery_summary.show(truncate=False)

print("\nM4 ANALYTICS EXECUTION COMPLETED.")

spark.stop()
