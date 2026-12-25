
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


# 1. Top 10 products by net sales within each category
def top_products_by_category(df: DataFrame) -> DataFrame:

    window_spec = (
        Window
        .partitionBy("category")
        .orderBy(F.desc("total_net_sales"))
    )

    return (
        df.groupBy("category", "product_id", "product_name")
        .agg(F.sum("net_sales").alias("total_net_sales"))
        .withColumn("rank", F.dense_rank().over(window_spec))
        .filter(F.col("rank") <= 10)
    )


# 2. Top 10 customers by spending within each city
def top_customers_by_city(df: DataFrame) -> DataFrame:

    window_spec = (
        Window
        .partitionBy("city")
        .orderBy(F.desc("total_spend"))
    )

    return (
        df.groupBy("city", "customer_id")
        .agg(F.sum("net_sales").alias("total_spend"))
        .withColumn("rank", F.dense_rank().over(window_spec))
        .filter(F.col("rank") <= 10)
    )


# 3. Running daily revenue
def running_daily_revenue(df: DataFrame) -> DataFrame:

    daily = (
        df.groupBy("order_date")
        .agg(F.sum("net_sales").alias("daily_revenue"))
    )

    window_spec = (
        Window
        .orderBy("order_date")
        .rowsBetween(Window.unboundedPreceding, Window.currentRow)
    )

    return daily.withColumn(
        "running_revenue",
        F.sum("daily_revenue").over(window_spec)
    )


# 4. Latest order for each customer
def latest_customer_orders(df: DataFrame) -> DataFrame:

    window_spec = (
        Window
        .partitionBy("customer_id")
        .orderBy(F.desc("order_date"), F.desc("order_id"))
    )

    return (
        df.withColumn("row_num", F.row_number().over(window_spec))
        .filter(F.col("row_num") == 1)
        .drop("row_num")
    )


if __name__ == "__main__":
    print("M5 Window Functions module loaded.")
