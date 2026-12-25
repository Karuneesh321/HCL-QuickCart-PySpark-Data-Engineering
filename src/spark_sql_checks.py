
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


def register_tables(
    spark: SparkSession,
    orders: DataFrame,
    customers: DataFrame,
    products: DataFrame,
    payments: DataFrame,
    deliveries: DataFrame
):
    orders.createOrReplaceTempView("orders")
    customers.createOrReplaceTempView("customers")
    products.createOrReplaceTempView("products")
    payments.createOrReplaceTempView("payments")
    deliveries.createOrReplaceTempView("deliveries")


# 1. Find duplicate order-line business keys
def duplicate_order_keys(spark):
    return spark.sql("""
        SELECT order_id, product_id, COUNT(*) AS duplicate_count
        FROM orders
        GROUP BY order_id, product_id
        HAVING COUNT(*) > 1
    """)


# 2. Find missing customer references
def missing_customers(spark):
    return spark.sql("""
        SELECT o.*
        FROM orders o
        LEFT ANTI JOIN customers c
        ON o.customer_id = c.customer_id
    """)


# 3. Find missing product references
def missing_products(spark):
    return spark.sql("""
        SELECT o.*
        FROM orders o
        LEFT ANTI JOIN products p
        ON o.product_id = p.product_id
    """)


# 4. Find orders with multiple payment records
def multiple_payment_orders(spark):
    return spark.sql("""
        SELECT order_id, COUNT(*) AS payment_count
        FROM payments
        GROUP BY order_id
        HAVING COUNT(*) > 1
    """)


# 5. Find orders without payment records
def orders_without_payments(spark):
    return spark.sql("""
        SELECT o.order_id
        FROM orders o
        LEFT ANTI JOIN payments p
        ON o.order_id = p.order_id
    """)


# 6. Find orders without delivery records
def orders_without_deliveries(spark):
    return spark.sql("""
        SELECT o.order_id
        FROM orders o
        LEFT ANTI JOIN deliveries d
        ON o.order_id = d.order_id
    """)


# 7. Compare sales before and after integration
# Call this using the original and integrated order-line DataFrames.
def compare_net_sales(original: DataFrame, integrated: DataFrame):
    original_total = original.agg(
        F.sum("net_sales").alias("original_sales")
    )

    integrated_total = integrated.agg(
        F.sum("net_sales").alias("integrated_sales")
    )

    return original_total.crossJoin(integrated_total)


# 8. Check row multiplication after integration
def check_row_counts(original: DataFrame, integrated: DataFrame):
    return {
        "original_rows": original.count(),
        "integrated_rows": integrated.count()
    }


if __name__ == "__main__":
    print("Spark SQL validation module loaded.")
