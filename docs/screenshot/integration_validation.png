
import csv
import time

from pyspark.sql import functions as F
from pyspark.sql.window import Window

from spark_utils import (
    create_spark, CLEANED_DIR,
    CURATED_DIR, REPORTS_DIR
)


def load_cleaned(spark):
    return {
        name: spark.read.parquet(str(CLEANED_DIR / name))
        for name in [
            "customers", "products", "orders",
            "payments", "deliveries"
        ]
    }


def write_report(filename, rows):
    with (REPORTS_DIR / filename).open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


def sales_metrics(df):
    return df.agg(
        F.count("*").alias("records"),
        F.sum("gross_amount").alias("gross_sales"),
        F.sum("discount").alias("discount"),
        F.sum("net_sales").alias("net_sales")
    ).first().asDict()


def summarize_payments(payments):
    return payments.groupBy("order_id").agg(
        F.count("*").alias("payment_attempt_count"),
        F.sum(
            F.when(
                F.col("payment_status") == "SUCCESS",
                F.col("payment_amount")
            ).otherwise(0)
        ).alias("successful_payment_amount"),
        F.sum(
            F.when(
                F.col("payment_status") == "REFUNDED",
                F.col("payment_amount")
            ).otherwise(0)
        ).alias("refunded_payment_amount"),
        F.sum(
            F.when(
                F.col("payment_status") == "SUCCESS", 1
            ).otherwise(0)
        ).alias("successful_payment_count"),
        F.sum(
            F.when(
                F.col("payment_status") == "FAILED", 1
            ).otherwise(0)
        ).alias("failed_payment_count"),
        F.max("payment_date").alias("latest_payment_date")
    )


# OPTIMIZED DELIVERY SUMMARY
def summarize_deliveries(deliveries):
    window = Window.partitionBy("order_id").orderBy(
        F.col("delivery_date").desc_nulls_last(),
        F.col("dispatch_date").desc_nulls_last(),
        F.col("delivery_id").desc()
    )

    count_window = Window.partitionBy("order_id")

    return (
        deliveries
        .withColumn(
            "delivery_record_count",
            F.count("*").over(count_window)
        )
        .withColumn(
            "_rank",
            F.row_number().over(window)
        )
        .filter(F.col("_rank") == 1)
        .select(
            "order_id",
            "delivery_id",
            "dispatch_date",
            "delivery_date",
            "delivery_status",
            "courier_partner",
            "delivery_duration_days",
            "delivery_record_count"
        )
    )


def integrate(sources):
    orders = sources["orders"]

    customers = sources["customers"].select(
        "customer_id", "customer_name",
        "customer_segment",
        F.col("city").alias("customer_city"),
        "registration_date"
    )

    products = sources["products"].select(
        "product_id", "product_name",
        "category", "brand",
        "list_price", "active_flag"
    )

    payments = summarize_payments(sources["payments"])
    deliveries = summarize_deliveries(sources["deliveries"])

    fact = (
        orders.join(customers, "customer_id", "left")
        .join(products, "product_id", "left")
        .join(payments, "order_id", "left")
        .join(deliveries, "order_id", "left")
        .withColumn(
            "payment_missing",
            F.col("payment_attempt_count").isNull()
        )
        .withColumn(
            "delivery_missing",
            F.col("delivery_record_count").isNull()
        )
        .fillna({
            "payment_attempt_count": 0,
            "successful_payment_count": 0,
            "failed_payment_count": 0,
            "successful_payment_amount": 0,
            "refunded_payment_amount": 0,
            "delivery_record_count": 0
        })
        .withColumn(
            "payment_status",
            F.when(
                F.col("payment_missing"), "MISSING"
            ).when(
                F.col("successful_payment_count") > 0,
                "SUCCESS"
            ).when(
                F.col("refunded_payment_amount") > 0,
                "REFUNDED"
            ).otherwise("NO_SUCCESS")
        )
        .withColumn(
            "delivery_status",
            F.coalesce(
                F.col("delivery_status"),
                F.lit("MISSING")
            )
        )
    )

    return fact, payments, deliveries


def validate_integration(orders, fact):
    before = sales_metrics(orders)
    after = sales_metrics(fact)

    unique_lines = fact.select(
        "order_line_id"
    ).distinct().count()

    missing_masters = fact.filter(
        F.col("customer_name").isNull()
        | F.col("product_name").isNull()
    ).count()

    checks = [
        ("Order-line count preserved",
         before["records"], after["records"]),
        ("Unique order lines",
         after["records"], unique_lines),
        ("Gross sales preserved",
         before["gross_sales"], after["gross_sales"]),
        ("Discount preserved",
         before["discount"], after["discount"]),
        ("Net sales preserved",
         before["net_sales"], after["net_sales"]),
        ("Missing master references",
         0, missing_masters)
    ]

    results = []

    for name, expected, actual in checks:
        status = "PASS" if expected == actual else "FAIL"

        results.append({
            "check": name,
            "expected": expected,
            "actual": actual,
            "status": status
        })

        print(
            f"{name}: Expected={expected}, "
            f"Actual={actual}, {status}"
        )

    write_report("integration_validation.csv", results)

    assert all(
        r["status"] == "PASS" for r in results
    ), "Integration validation failed"

    return after


def reconcile(sources, fact):
    order_keys = sources["orders"].select(
        "order_id"
    ).distinct()

    unmatched_payments = sources["payments"].join(
        order_keys, "order_id", "left_anti"
    )

    unmatched_deliveries = sources["deliveries"].join(
        order_keys, "order_id", "left_anti"
    )

    observations = {
        "orders_missing_payments": (
            fact.filter("payment_missing")
            .select("order_id").distinct().count()
        ),
        "orders_missing_deliveries": (
            fact.filter("delivery_missing")
            .select("order_id").distinct().count()
        ),
        "unmatched_payment_records": (
            unmatched_payments.count()
        ),
        "unmatched_delivery_records": (
            unmatched_deliveries.count()
        )
    }

    print("\nRECONCILIATION OBSERVATIONS")

    for metric, count in observations.items():
        print(f"{metric}: {count:,}")

    write_report(
        "integration_reconciliation.csv",
        [
            {"metric": metric, "count": count}
            for metric, count in observations.items()
        ]
    )

    return unmatched_payments, unmatched_deliveries


def main():
    spark = create_spark("QuickCart-M3-Integration")
    start = time.perf_counter()

    try:
        print("=" * 75)
        print("QUICKCART - M3 MULTI-SOURCE INTEGRATION")
        print("=" * 75)

        sources = load_cleaned(spark)

        fact, payments, deliveries = integrate(sources)
        fact = fact.cache()

        metrics = validate_integration(
            sources["orders"], fact
        )

        unmatched_payments, unmatched_deliveries = (
            reconcile(sources, fact)
        )

        outputs = {
            "integrated_sales": fact,
            "payment_order_summary": payments,
            "delivery_order_summary": deliveries,
            "unmatched_payments": unmatched_payments,
            "unmatched_deliveries": unmatched_deliveries
        }

        print("\nWRITING CURATED DATASETS")

        for name, df in outputs.items():
            df.write.mode("overwrite").parquet(
                str(CURATED_DIR / name)
            )
            print(f"{name}: SAVED")

        readback = spark.read.parquet(
            str(CURATED_DIR / "integrated_sales")
        )

        assert sales_metrics(readback) == metrics

        print("\nOUTPUT VALIDATION")
        print("Integrated records:", metrics["records"])
        print("Gross sales:", metrics["gross_sales"])
        print("Total discount:", metrics["discount"])
        print("Net sales:", metrics["net_sales"])
        print("Parquet readback: PASS")
        print("Integration checks: 6/6 PASS")
        print("Elapsed seconds:",
              round(time.perf_counter() - start, 2))
        print("M3 Integration Result: PASS")
        print("=" * 75)

        fact.unpersist()

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
