import csv

from pyspark.sql import functions as F

from spark_utils import (
    create_spark, CLEANED_DIR,
    REJECTED_DIR, REPORTS_DIR
)
from ingestion import read_source


def main():
    spark = create_spark("QuickCart-T06-Investigation")

    try:
        raw = read_source(spark, "orders")
        clean = spark.read.parquet(
            str(CLEANED_DIR / "orders")
        )
        rejected = spark.read.parquet(
            str(REJECTED_DIR / "orders")
        )

        raw_bad_dates = raw.filter(
            F.col("order_date").isNull()
            | ~F.col("order_date").rlike(
                r"^\d{4}-\d{2}-\d{2}$"
            )
            | F.expr(
                "try_cast(order_date AS DATE)"
            ).isNull()
        )

        raw_missing_customer = raw.filter(
            F.col("customer_id").isNull()
            | (F.trim("customer_id") == "")
        )

        before_dates = raw_bad_dates.count()
        before_nulls = raw_missing_customer.count()

        print("=" * 70)
        print("T06 - BEFORE CLEANSING")
        print("=" * 70)

        print("Malformed or missing order dates:", before_dates)
        print("Missing customer IDs:", before_nulls)

        print("\nMalformed date examples:")
        raw_bad_dates.select(
            "order_id", "order_date", "customer_id"
        ).show(5, truncate=False)

        print("\nMissing customer examples:")
        raw_missing_customer.select(
            "order_id", "order_date", "customer_id"
        ).show(5, truncate=False)

        print("\n" + "=" * 70)
        print("T06 - AFTER CLEANSING")
        print("=" * 70)

        after_dates = clean.filter(
            F.col("order_date").isNull()
        ).count()

        after_nulls = clean.filter(
            F.col("customer_id").isNull()
            | (F.trim("customer_id") == "")
        ).count()

        quarantined_dates = rejected.filter(
            F.col("rejection_reason").contains(
                "INVALID_ORDER_DATE"
            )
        ).count()

        quarantined_nulls = rejected.filter(
            F.col("rejection_reason").contains(
                "MISSING_CUSTOMER_ID"
            )
        ).count()

        checks = [
            {
                "check": "Malformed or missing order dates",
                "before": before_dates,
                "after": after_dates,
                "quarantined": quarantined_dates
            },
            {
                "check": "Missing customer IDs",
                "before": before_nulls,
                "after": after_nulls,
                "quarantined": quarantined_nulls
            }
        ]

        for row in checks:
            row["status"] = (
                "PASS"
                if row["before"] > 0
                and row["after"] == 0
                and row["before"] == row["quarantined"]
                else "FAIL"
            )

            print(
                f"{row['check']}: "
                f"Before={row['before']}, "
                f"After={row['after']}, "
                f"Quarantined={row['quarantined']}, "
                f"{row['status']}"
            )

        print("\nQuarantined record examples:")

        rejected.filter(
            F.col("rejection_reason").contains(
                "INVALID_ORDER_DATE"
            )
            | F.col("rejection_reason").contains(
                "MISSING_CUSTOMER_ID"
            )
        ).select(
            "order_id", "order_date",
            "customer_id", "rejection_reason"
        ).show(8, truncate=False)

        path = REPORTS_DIR / "t06_investigation.csv"

        with path.open("w", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=list(checks[0])
            )
            writer.writeheader()
            writer.writerows(checks)

        passed = sum(
            r["status"] == "PASS" for r in checks
        )

        print(f"\nT06 checks: {passed}/2")

        assert passed == 2, "T06 investigation failed"

        print("T06 Investigation Result: PASS")
        print("=" * 70)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
