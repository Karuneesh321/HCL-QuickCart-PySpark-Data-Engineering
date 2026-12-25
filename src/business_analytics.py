
from pyspark.sql import DataFrame
from pyspark.sql import functions as F


# 1. Daily net sales
def daily_sales(df: DataFrame) -> DataFrame:
    return (
        df.groupBy("order_date")
        .agg(
            F.sum("net_sales").alias("daily_net_sales"),
            F.countDistinct("order_id").alias("order_count")
        )
        .orderBy("order_date")
    )


# 2. Monthly net sales
def monthly_sales(df: DataFrame) -> DataFrame:
    return (
        df.withColumn(
            "order_month",
            F.date_format("order_date", "yyyy-MM")
        )
        .groupBy("order_month")
        .agg(
            F.sum("net_sales").alias("monthly_net_sales")
        )
        .orderBy("order_month")
    )


# 3. Revenue by product category
def category_revenue(df: DataFrame) -> DataFrame:
    return (
        df.groupBy("category")
        .agg(
            F.sum("net_sales").alias("total_revenue")
        )
        .orderBy(F.desc("total_revenue"))
    )


# 4. Revenue by sales channel
def channel_revenue(df: DataFrame) -> DataFrame:
    return (
        df.groupBy("channel")
        .agg(
            F.sum("net_sales").alias("total_revenue")
        )
        .orderBy(F.desc("total_revenue"))
    )


# 5. Customer order count, spending and latest order
def customer_summary(df: DataFrame) -> DataFrame:
    return (
        df.groupBy("customer_id")
        .agg(
            F.countDistinct("order_id").alias("order_count"),
            F.sum("net_sales").alias("total_spend"),
            F.max("order_date").alias("latest_order_date")
        )
        .orderBy(F.desc("total_spend"))
    )


# 6. Payment status summary
# Use the payment dataset separately, not the raw joined orders.
def payment_status_summary(payments: DataFrame) -> DataFrame:
    return (
        payments.groupBy("payment_status")
        .agg(
            F.count("*").alias("payment_count"),
            F.sum("payment_amount").alias("total_payment_amount")
        )
    )


# 7. Missing or unmatched payments
def missing_payments(orders: DataFrame, payments: DataFrame) -> DataFrame:
    payment_orders = payments.select("order_id").distinct()

    return orders.join(
        payment_orders,
        on="order_id",
        how="left_anti"
    )


# 8. Delivery duration and delivery status
def delivery_summary(deliveries: DataFrame) -> DataFrame:
    return (
        deliveries
        .withColumn(
            "delivery_duration_days",
            F.datediff("delivery_date", "dispatch_date")
        )
        .groupBy("delivery_status")
        .agg(
            F.count("*").alias("delivery_count"),
            F.avg("delivery_duration_days").alias(
                "average_delivery_days"
            )
        )
    )


if __name__ == "__main__":
    print("Business Analytics module loaded.")
