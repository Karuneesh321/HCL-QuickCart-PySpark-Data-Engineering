
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

spark = (
    SparkSession.builder
    .appName("QuickCart-M5-Window-Functions")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

# Read integrated Parquet files directly
folder = Path("data/curated/integrated_sales")
files = [str(f.resolve()) for f in folder.glob("*.parquet")]

if not files:
    raise FileNotFoundError("Integrated Parquet files not found.")

df = spark.read.parquet(*files)

# 1. Top 10 products within each category
product_sales = (
    df.groupBy("category", "product_id", "product_name")
    .agg(F.sum("net_sales").alias("total_net_sales"))
)

product_window = (
    Window.partitionBy("category")
    .orderBy(F.desc("total_net_sales"))
)

top_products = (
    product_sales
    .withColumn("category_rank", F.dense_rank().over(product_window))
    .filter(F.col("category_rank") <= 10)
    .orderBy("category", "category_rank")
)

print("\n========== TOP 10 PRODUCTS BY CATEGORY ==========")
top_products.show(30, truncate=False)

# 2. Top 10 customers within each order city
customer_city_sales = (
    df.groupBy("city", "customer_id", "customer_name")
    .agg(F.sum("net_sales").alias("total_spend"))
)

city_window = (
    Window.partitionBy("city")
    .orderBy(F.desc("total_spend"))
)

top_customers = (
    customer_city_sales
    .withColumn("city_rank", F.dense_rank().over(city_window))
    .filter(F.col("city_rank") <= 10)
    .orderBy("city", "city_rank")
)

print("\n========== TOP 10 CUSTOMERS BY CITY ==========")
top_customers.show(50, truncate=False)

# 3. Running daily revenue
daily_revenue = (
    df.groupBy("order_date")
    .agg(F.sum("net_sales").alias("daily_net_sales"))
)

running_window = (
    Window.orderBy("order_date")
    .rowsBetween(Window.unboundedPreceding, Window.currentRow)
)

running_revenue = (
    daily_revenue
    .withColumn(
        "running_total_revenue",
        F.sum("daily_net_sales").over(running_window)
    )
    .orderBy("order_date")
)

print("\n========== RUNNING DAILY REVENUE ==========")
running_revenue.show(15, truncate=False)

# 4. Latest order for each customer
# First aggregate lines to order grain
customer_orders = (
    df.groupBy("customer_id", "customer_name", "order_id", "order_date")
    .agg(F.sum("net_sales").alias("order_net_sales"))
)

latest_window = (
    Window.partitionBy("customer_id")
    .orderBy(F.desc("order_date"), F.desc("order_id"))
)

latest_orders = (
    customer_orders
    .withColumn("row_num", F.row_number().over(latest_window))
    .filter(F.col("row_num") == 1)
    .drop("row_num")
)

print("\n========== LATEST ORDER PER CUSTOMER ==========")
latest_orders.show(15, truncate=False)

print("\nM5 WINDOW FUNCTIONS EXECUTION COMPLETED.")

spark.stop()

