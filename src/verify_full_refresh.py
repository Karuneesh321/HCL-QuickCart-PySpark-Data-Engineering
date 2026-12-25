from pathlib import Path

from spark_utils import create_spark, ROOT
from integration import write_report

BASELINE = Path("/tmp/quickcart_baseline")

DATASETS = [
    "cleaned/customers",
    "cleaned/products",
    "cleaned/orders",
    "cleaned/payments",
    "cleaned/deliveries",
    "rejected/customers",
    "rejected/products",
    "rejected/orders",
    "rejected/payments",
    "rejected/deliveries",
    "curated/integrated_sales",
    "curated/payment_order_summary",
    "curated/delivery_order_summary",
    "curated/unmatched_payments",
    "curated/unmatched_deliveries",
    "curated/sales_partitioned"
]


def main():
    spark = create_spark("QuickCart-Full-Refresh-Check")
    results = []

    try:
        for name in DATASETS:
            old = spark.read.parquet(
                str(BASELINE / "data" / name)
            )

            new = spark.read.parquet(
                str(ROOT / "data" / name)
            ).select(*old.columns)

            old_count = old.count()
            new_count = new.count()

            missing = old.exceptAll(new).count()
            additional = new.exceptAll(old).count()

            passed = (
                old_count == new_count
                and missing == 0
                and additional == 0
            )

            status = "PASS" if passed else "FAIL"

            results.append({
                "dataset": name,
                "baseline_count": old_count,
                "rerun_count": new_count,
                "missing_rows": missing,
                "additional_rows": additional,
                "status": status
            })

            print(
                f"{name}: {old_count} -> {new_count}, "
                f"missing={missing}, "
                f"additional={additional}, {status}"
            )

        write_report(
            "full_refresh_validation.csv", results
        )

        passed = sum(
            r["status"] == "PASS" for r in results
        )

        print(f"Full refresh checks: {passed}/{len(results)}")

        assert passed == len(results)

        print("Full Refresh Validation: PASS")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
