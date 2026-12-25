from pyspark.sql import functions as F

from spark_utils import create_spark, CURATED_DIR
from integration import (
    load_cleaned, sales_metrics, write_report
)


def investigate(spark):
    sources = load_cleaned(spark)

    orders = sources["orders"]
    payments = sources["payments"]

    baseline = sales_metrics(orders)

    naive = orders.join(
        payments.select("order_id", "payment_id"),
        "order_id",
        "left"
    )

    before = sales_metrics(naive)

    print("=" * 70)
    print("T03 - BEFORE CORRECTION")
    print("=" * 70)

    print("Original order lines:", baseline["records"])
    print("Rows after direct join:", before["records"])
    print("Original net sales:", baseline["net_sales"])
    print("Net sales after direct join:", before["net_sales"])

    print(
        "Additional rows:",
        before["records"] - baseline["records"]
    )

    print(
        "Inflated net sales:",
        before["net_sales"] - baseline["net_sales"]
    )

    print("\nExample multiplied order lines:")

    naive.groupBy("order_line_id").count().filter(
        F.col("count") > 1
    ).show(5, truncate=False)

    return baseline, before


def validate_correction(spark, baseline, before):
    corrected = spark.read.parquet(
        str(CURATED_DIR / "integrated_sales")
    )

    after = sales_metrics(corrected)

    print("\n" + "=" * 70)
    print("T03 - AFTER CORRECTION")
    print("=" * 70)

    print("Corrected order lines:", after["records"])
    print("Corrected net sales:", after["net_sales"])

    print(
        "Remaining additional rows:",
        after["records"] - baseline["records"]
    )

    print(
        "Remaining sales inflation:",
        after["net_sales"] - baseline["net_sales"]
    )

    checks = []

    for metric, key in [
        ("Order-line count", "records"),
        ("Net sales", "net_sales")
    ]:
        passed = (
            before[key] > baseline[key]
            and after[key] == baseline[key]
        )

        checks.append({
            "metric": metric,
            "baseline": baseline[key],
            "before": before[key],
            "after": after[key],
            "status": "PASS" if passed else "FAIL"
        })

    write_report("t03_investigation.csv", checks)

    passed = sum(
        r["status"] == "PASS" for r in checks
    )

    print(f"T03 checks: {passed}/2")

    assert passed == 2, "T03 investigation failed"

    print("T03 Investigation Result: PASS")
    print("=" * 70)


def main():
    spark = create_spark("QuickCart-T03-Investigation")

    try:
        baseline, before = investigate(spark)

        validate_correction(
            spark, baseline, before
        )

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
