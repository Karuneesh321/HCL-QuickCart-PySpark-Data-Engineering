
from pathlib import Path
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("QuickCart-Spark-SQL-Checks")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

# Read integrated Parquet files
folder = Path("data/curated/integrated_sales")
files = [str(f.resolve()) for f in folder.glob("*.parquet")]

if not files:
    raise FileNotFoundError("Integrated Parquet files not found.")

df = spark.read.parquet(*files)

# Register SQL table
df.createOrReplaceTempView("integrated_sales")

print("\n========== CHECK 1: TOTAL RECORDS ==========")
spark.sql("""
SELECT COUNT(*) AS total_records
FROM integrated_sales
""").show()

print("\n========== CHECK 2: DUPLICATE ORDER LINES ==========")
spark.sql("""
SELECT COUNT(*) AS duplicate_keys
FROM (
    SELECT order_line_id
    FROM integrated_sales
    GROUP BY order_line_id
    HAVING COUNT(*) > 1
) duplicates
""").show()

print("\n========== CHECK 3: MISSING CUSTOMER REFERENCES ==========")
spark.sql("""
SELECT COUNT(*) AS missing_customers
FROM integrated_sales
WHERE customer_id IS NULL OR TRIM(customer_id) = ''
""").show()

print("\n========== CHECK 4: MISSING PRODUCT REFERENCES ==========")
spark.sql("""
SELECT COUNT(*) AS missing_products
FROM integrated_sales
WHERE product_id IS NULL OR TRIM(product_id) = ''
""").show()

print("\n========== CHECK 5: PAYMENT STATUS SUMMARY ==========")
spark.sql("""
SELECT
    payment_status,
    COUNT(DISTINCT order_id) AS order_count
FROM integrated_sales
GROUP BY payment_status
ORDER BY payment_status
""").show()

print("\n========== CHECK 6: MISSING PAYMENT ORDERS ==========")
spark.sql("""
SELECT COUNT(DISTINCT order_id) AS missing_payment_orders
FROM integrated_sales
WHERE payment_missing = TRUE
""").show()

print("\n========== CHECK 7: MISSING DELIVERY ORDERS ==========")
spark.sql("""
SELECT COUNT(DISTINCT order_id) AS missing_delivery_orders
FROM integrated_sales
WHERE delivery_missing = TRUE
""").show()

print("\n========== CHECK 8: REVENUE VALIDATION ==========")
spark.sql("""
SELECT
    SUM(gross_amount) AS gross_sales,
    SUM(discount) AS total_discount,
    SUM(net_sales) AS net_sales
FROM integrated_sales
""").show(truncate=False)

print("\n========== CHECK 9: DELIVERY STATUS SUMMARY ==========")
spark.sql("""
SELECT
    delivery_status,
    COUNT(DISTINCT order_id) AS order_count,
    ROUND(AVG(delivery_duration_days), 2) AS avg_delivery_days
FROM integrated_sales
GROUP BY delivery_status
ORDER BY delivery_status
""").show(truncate=False)

print("\nSPARK SQL CHECKS COMPLETED.")

spark.stop()

