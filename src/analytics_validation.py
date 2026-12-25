import os
import csv
import pyspark
from pathlib import Path
from decimal import Decimal
from collections import defaultdict
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ["SPARK_HOME"] = str(
    Path(pyspark.__file__).parent
)

spark = (
    SparkSession.builder
    .appName("QuickCart-Analytics-QA")
    .master("local[2]")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.ui.enabled", "false")
    .config(
        "spark.hadoop.fs.file.impl",
        "org.apache.hadoop.fs.RawLocalFileSystem"
    )
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = DATA / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)

results = []


def save_csv(filename, headers, rows):
    with (REPORTS / filename).open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def test(test_id, description, expected, actual):
    status = "PASS" if expected == actual else "FAIL"

    results.append([
        test_id, description,
        expected, actual, status
    ])

    print(f"\n{test_id}: {description}")
    print(f"Expected: {expected}")
    print(f"Actual  : {actual}")
    print(f"Status  : {status}")


def calculate_rankings(groups):
    output = []

    for group, values in sorted(groups.items()):
        ordered = sorted(
            values,
            key=lambda x: x[-1],
            reverse=True
        )

        rank = 0
        previous = None

        for item in ordered:
            amount = item[-1]

            if amount != previous:
                rank += 1
                previous = amount

            if rank > 10:
                break

            output.append([group, *item, rank])

    return output


try:
    folder = DATA / "curated/integrated_sales"

    files = sorted(folder.rglob("*.parquet"))

    if not files:
        raise FileNotFoundError(str(folder))

    df = spark.read.parquet(
        *[f.resolve().as_posix() for f in files]
    )

    df = df.withColumn(
        "net_sales",
        F.col("net_sales").cast("decimal(28,2)")
    )

    baseline = Decimal("3296607603.18")

    # 1. Independent product rankings

    print("\n===== PRODUCT RANKINGS =====")

    product_sales = (
        df.groupBy(
            "category", "product_id", "product_name"
        )
        .agg(F.sum("net_sales").alias("revenue"))
        .collect()
    )

    product_groups = defaultdict(list)

    for row in product_sales:
        product_groups[row["category"]].append([
            row["product_id"],
            row["product_name"],
            row["revenue"]
        ])

    product_rankings = calculate_rankings(
        product_groups
    )

    save_csv(
        "qa_product_rankings.csv",
        [
            "category", "product_id",
            "product_name", "total_net_sales", "rank"
        ],
        product_rankings
    )

    test(
        "TC24",
        "Product aggregation revenue",
        baseline,
        sum(row["revenue"] for row in product_sales)
    )

    # 2. Independent customer rankings

    print("\n===== CUSTOMER RANKINGS =====")

    customer_sales = (
        df.groupBy(
            "city", "customer_id", "customer_name"
        )
        .agg(F.sum("net_sales").alias("spend"))
        .collect()
    )

    customer_groups = defaultdict(list)

    for row in customer_sales:
        customer_groups[row["city"]].append([
            row["customer_id"],
            row["customer_name"],
            row["spend"]
        ])

    customer_rankings = calculate_rankings(
        customer_groups
    )

    save_csv(
        "qa_customer_rankings.csv",
        [
            "city", "customer_id",
            "customer_name", "total_spend", "rank"
        ],
        customer_rankings
    )

    test(
        "TC25",
        "Customer aggregation revenue",
        baseline,
        sum(row["spend"] for row in customer_sales)
    )

    # 3. Independent running revenue

    print("\n===== RUNNING DAILY REVENUE =====")

    daily = (
        df.groupBy("order_date")
        .agg(F.sum("net_sales").alias("revenue"))
        .orderBy("order_date")
        .collect()
    )

    running_total = Decimal("0.00")
    daily_results = []

    for row in daily:
        running_total += row["revenue"]

        daily_results.append([
            row["order_date"],
            row["revenue"],
            running_total
        ])

    save_csv(
        "qa_running_revenue.csv",
        [
            "order_date",
            "daily_revenue",
            "running_revenue"
        ],
        daily_results
    )

    test(
        "TC26",
        "Final cumulative revenue",
        baseline,
        running_total
    )

    # 4. Latest order per customer

    print("\n===== LATEST CUSTOMER ORDERS =====")

    customer_orders = (
        df.groupBy(
            "customer_id", "customer_name",
            "order_id", "order_date"
        )
        .agg(F.sum("net_sales").alias("order_sales"))
        .collect()
    )

    latest = {}

    for row in customer_orders:
        customer = row["customer_id"]

        current_key = (
            row["order_date"], row["order_id"]
        )

        if customer not in latest:
            latest[customer] = row
        else:
            previous = latest[customer]

            previous_key = (
                previous["order_date"],
                previous["order_id"]
            )

            if current_key > previous_key:
                latest[customer] = row

    latest_rows = [
        [
            row["customer_id"],
            row["customer_name"],
            row["order_id"],
            row["order_date"],
            row["order_sales"]
        ]
        for row in latest.values()
    ]

    save_csv(
        "qa_latest_customer_orders.csv",
        [
            "customer_id", "customer_name",
            "order_id", "order_date", "order_net_sales"
        ],
        latest_rows
    )

    test(
        "TC27",
        "One latest order per active customer",
        df.select("customer_id").distinct().count(),
        len(latest_rows)
    )

    # Save analytics testing summary

    save_csv(
        "qa_analytics_validation.csv",
        [
            "test_id", "description",
            "expected", "actual", "status"
        ],
        results
    )

    passed = sum(
        1 for row in results if row[-1] == "PASS"
    )

    print("\n===== ANALYTICS QA SUMMARY =====")
    print(f"Total tests: {len(results)}")
    print(f"Passed     : {passed}")
    print(f"Failed     : {len(results) - passed}")

    print("\nAll analytics reports generated.")

finally:
    spark.stop()