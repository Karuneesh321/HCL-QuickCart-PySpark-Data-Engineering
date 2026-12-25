
import time
import statistics

from pyspark.sql import functions as F

from spark_utils import create_spark
from integration import (
    load_cleaned,
    summarize_payments,
    summarize_deliveries
)


def benchmark_join(name, df, right_column, trials=3):
    print("\n" + "=" * 60)
    print("JOIN PERFORMANCE:", name)
    print("=" * 60)

    def run_action():
        return df.agg(
            F.count("*").alias("record_count"),
            F.count(right_column).alias("matched_records")
        ).first()

    # Warm-up run (not included in benchmark timings)
    warmup_result = run_action()

    times = []

    for i in range(trials):
        start = time.perf_counter()
        result = run_action()
        elapsed = time.perf_counter() - start

        times.append(elapsed)

        print(f"Trial {i + 1}: {elapsed:.3f} seconds")

        # Verify output consistency
        if (
            result["record_count"] != warmup_result["record_count"]
            or result["matched_records"] != warmup_result["matched_records"]
        ):
            raise ValueError(f"Join results changed: {name}")

    average_time = statistics.mean(times)
    median_time = statistics.median(times)

    print("\nOutput records:", warmup_result["record_count"])
    print("Matched records:", warmup_result["matched_records"])
    print("Average time:", round(average_time, 3), "seconds")
    print("Median time:", round(median_time, 3), "seconds")

    print("\nPhysical Execution Plan:")
    df.explain(mode="formatted")

    return {
        "join": name,
        "records": warmup_result["record_count"],
        "matched": warmup_result["matched_records"],
        "average_seconds": round(average_time, 3),
        "median_seconds": round(median_time, 3)
    }


def main():
    spark = create_spark("QuickCart-Join-Performance")

    try:
        print("=" * 75)
        print("QUICKCART - T05 SLOW JOIN PERFORMANCE INVESTIGATION")
        print("=" * 75)

        sources = load_cleaned(spark)

        orders = sources["orders"]

        customers = sources["customers"].select(
            "customer_id",
            "customer_name",
            "customer_segment",
            F.col("city").alias("customer_city"),
            "registration_date"
        )

        products = sources["products"].select(
            "product_id",
            "product_name",
            "category",
            "brand",
            "list_price",
            "active_flag"
        )

        payments = summarize_payments(sources["payments"])

        deliveries = summarize_deliveries(
            sources["deliveries"]
        )

        results = []

        # Join 1: Orders + Customers
        customer_join = orders.join(
            customers,
            "customer_id",
            "left"
        )

        results.append(
            benchmark_join(
                "Orders + Customers",
                customer_join,
                "customer_name"
            )
        )

        # Join 2: Orders + Products
        product_join = orders.join(
            products,
            "product_id",
            "left"
        )

        results.append(
            benchmark_join(
                "Orders + Products",
                product_join,
                "product_name"
            )
        )

        # Join 3: Orders + Payments
        payment_join = orders.join(
            payments,
            "order_id",
            "left"
        )

        results.append(
            benchmark_join(
                "Orders + Payments",
                payment_join,
                "payment_attempt_count"
            )
        )

        # Join 4: Orders + Deliveries
        delivery_join = orders.join(
            deliveries,
            "order_id",
            "left"
        )

        results.append(
            benchmark_join(
                "Orders + Deliveries",
                delivery_join,
                "delivery_record_count"
            )
        )

        # Final summary
        print("\n" + "=" * 75)
        print("JOIN PERFORMANCE SUMMARY")
        print("=" * 75)

        for result in results:
            print(result)

        slowest = max(
            results,
            key=lambda x: x["average_seconds"]
        )

        print("\nSlowest join in this benchmark:")
        print(slowest["join"])
        print(
            "Average execution time:",
            slowest["average_seconds"],
            "seconds"
        )

        print("\nT05 Performance Investigation Completed.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()

