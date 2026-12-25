import os
import csv
import pyspark
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Configure Spark automatically
os.environ["SPARK_HOME"] = str(
    Path(pyspark.__file__).parent
)

spark = (
    SparkSession.builder
    .appName("QuickCart-Independent-QA")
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

results = []


# Updated Parquet reader
def read_parquet(folder):
    folder = Path(folder).resolve()
    files = sorted(folder.rglob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            f"No Parquet files found in {folder}"
        )

    return spark.read.option(
        "basePath", folder.as_posix()
    ).parquet(
        *[f.resolve().as_posix() for f in files]
    )


# Record test results
def test(test_id, description, expected, actual):
    status = "PASS" if expected == actual else "FAIL"

    results.append([
        test_id,
        description,
        expected,
        actual,
        status
    ])

    print(f"\n{test_id}: {description}")
    print(f"Expected : {expected}")
    print(f"Actual   : {actual}")
    print(f"Status   : {status}")


# Calculate total net sales
def total_sales(df):
    return df.select(
        F.sum(
            F.col("net_sales").cast("decimal(28,2)")
        ).alias("total")
    ).first()["total"]


try:
    print("\n===== INDEPENDENT QA TESTING =====")

    print("\nLoading datasets...")

    orders = read_parquet(DATA / "cleaned/orders")
    customers = read_parquet(DATA / "cleaned/customers")
    products = read_parquet(DATA / "cleaned/products")
    payments = read_parquet(DATA / "cleaned/payments")
    deliveries = read_parquet(DATA / "cleaned/deliveries")

    integrated = read_parquet(
        DATA / "curated/integrated_sales"
    )

    partitioned = read_parquet(
        DATA / "curated/sales_partitioned"
    )

    print("Datasets loaded successfully!")

    order_count = orders.count()
    integrated_count = integrated.count()

    # TC01 - Join multiplication
    test(
        "TC01",
        "Order-line count preserved after integration",
        order_count,
        integrated_count
    )

    # TC02 - Duplicate order lines
    duplicate_orders = (
        orders.groupBy("order_line_id")
        .count()
        .filter(F.col("count") > 1)
        .count()
    )

    test(
        "TC02",
        "Duplicate business keys in clean orders",
        0,
        duplicate_orders
    )

    # TC03 - Duplicate integrated records
    duplicate_integrated = (
        integrated.groupBy("order_line_id")
        .count()
        .filter(F.col("count") > 1)
        .count()
    )

    test(
        "TC03",
        "Duplicate integrated order-line keys",
        0,
        duplicate_integrated
    )

    # TC04 - Missing customer references
    missing_customers = orders.join(
        customers.select("customer_id").distinct(),
        "customer_id",
        "left_anti"
    ).count()

    test(
        "TC04",
        "Missing customer references",
        0,
        missing_customers
    )

    # TC05 - Missing product references
    missing_products = orders.join(
        products.select("product_id").distinct(),
        "product_id",
        "left_anti"
    ).count()

    test(
        "TC05",
        "Missing product references",
        0,
        missing_products
    )

    # TC06 - Net sales reconciliation
    calculated_orders = orders.withColumn(
        "net_sales",
        (
            F.col("quantity") * F.col("unit_price")
            - F.col("discount")
        ).cast("decimal(28,2)")
    )

    test(
        "TC06",
        "Net sales preserved after integration",
        total_sales(calculated_orders),
        total_sales(integrated)
    )

    # TC07 - Missing payments
    missing_payments = orders.join(
        payments.select("order_id").distinct(),
        "order_id",
        "left_anti"
    ).count()

    test(
        "TC07",
        "Order lines with missing payments",
        5052,
        missing_payments
    )

    # TC08 - Missing deliveries
    missing_deliveries = orders.join(
        deliveries.select("order_id").distinct(),
        "order_id",
        "left_anti"
    ).count()

    test(
        "TC08",
        "Order lines with missing deliveries",
        10071,
        missing_deliveries
    )

    # TC09 - Unmatched payments
    unmatched_payments = payments.join(
        orders.select("order_id").distinct(),
        "order_id",
        "left_anti"
    ).count()

    test(
        "TC09",
        "Unmatched payment records",
        853,
        unmatched_payments
    )

    # TC10 - Unmatched deliveries
    unmatched_deliveries = deliveries.join(
        orders.select("order_id").distinct(),
        "order_id",
        "left_anti"
    ).count()

    test(
        "TC10",
        "Unmatched delivery records",
        821,
        unmatched_deliveries
    )

    # TC11 - Parquet output count
    test(
        "TC11",
        "Partitioned Parquet record count",
        integrated_count,
        partitioned.count()
    )

    # TC12 - Parquet revenue validation
    test(
        "TC12",
        "Partitioned Parquet net sales",
        total_sales(integrated),
        total_sales(partitioned)
    )

    # TC13 - Missing order lines after integration
    missing_lines = orders.select(
        "order_line_id"
    ).join(
        integrated.select("order_line_id").distinct(),
        "order_line_id",
        "left_anti"
    ).count()

    test(
        "TC13",
        "Missing order lines after integration",
        0,
        missing_lines
    )

    # TC14 - Unexpected order lines after integration
    unexpected_lines = integrated.select(
        "order_line_id"
    ).join(
        orders.select("order_line_id").distinct(),
        "order_line_id",
        "left_anti"
    ).count()

    test(
        "TC14",
        "Unexpected order lines after integration",
        0,
        unexpected_lines
    )

    # Investigate multiple payment records
    multiple_payments = (
        payments.groupBy("order_id")
        .count()
        .filter(F.col("count") > 1)
    )

    print("\n===== PAYMENT INVESTIGATION =====")

    multiple_payment_count = multiple_payments.count()

    print(
        "Orders with multiple payments:",
        multiple_payment_count
    )

    multiple_payments.show(10, truncate=False)

    # Inspect saved Parquet schema
    print("\n===== PARQUET SCHEMA =====")
    partitioned.printSchema()

    # Generate independent testing report
    report = DATA / "reports/qa_testing_report.csv"

    report.parent.mkdir(
        parents=True, exist_ok=True
    )

    with report.open("w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "test_id",
            "description",
            "expected",
            "actual",
            "status"
        ])

        writer.writerows(results)

    # Save payment investigation
    payment_report = (
        DATA / "reports/qa_payment_investigation.csv"
    )

    with payment_report.open("w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow(["metric", "count"])

        writer.writerow([
            "orders_with_multiple_payments",
            multiple_payment_count
        ])

        writer.writerow([
            "order_lines_missing_payments",
            missing_payments
        ])

        writer.writerow([
            "unmatched_payment_records",
            unmatched_payments
        ])

    # Final summary
    passed = sum(
        1 for row in results if row[-1] == "PASS"
    )

    failed = len(results) - passed

    print("\n===== FINAL QA SUMMARY =====")
    print(f"Total tests : {len(results)}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")

    print("\nReports generated successfully:")
    print(report)
    print(payment_report)

except Exception as e:
    print("\nQA ERROR:")
    print(str(e))
    raise

finally:
    spark.stop()