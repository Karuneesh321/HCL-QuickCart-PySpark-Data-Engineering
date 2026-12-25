import csv
import time
from functools import reduce

from pyspark.sql import functions as F
from pyspark.sql.window import Window

from spark_utils import (
    create_spark, CLEANED_DIR,
    REJECTED_DIR, REPORTS_DIR
)
from ingestion import load_sources
from schemas import BUSINESS_KEYS, SOURCE_COLUMNS


def missing(column):
    return (
        F.col(column).isNull()
        | (F.trim(F.col(column)) == "")
    )


def normalize(df, name):
    # Preserve original source values for quarantine.
    df = df.withColumn(
        "raw_record",
        F.to_json(
            F.struct(*SOURCE_COLUMNS[name]),
            {"ignoreNullFields": "false"}
        )
    )

    for column in SOURCE_COLUMNS[name]:
        df = df.withColumn(
            column,
            F.when(
                F.trim(F.col(column)) == "",
                F.lit(None)
            ).otherwise(F.trim(F.col(column)))
        )

    return df


def add_date(df, column):
    return df.withColumn(
        f"{column}_parsed",
        F.expr(f"try_cast({column} AS DATE)")
    )


def add_number(df, column, dtype):
    return df.withColumn(
        f"{column}_parsed",
        F.expr(f"try_cast({column} AS {dtype})")
    )


def invalid_date(column, required=True):
    invalid = (
        F.col(column).isNotNull()
        & (
            ~F.col(column).rlike(r"^\d{4}-\d{2}-\d{2}$")
            | F.col(f"{column}_parsed").isNull()
        )
    )

    if required:
        invalid = invalid | missing(column)

    return invalid


def invalid_enum(column, values):
    return missing(column) | ~F.col(column).isin(values)


def cleanse_dataset(name, df, masters=None):
    df = normalize(df, name)
    key = BUSINESS_KEYS[name]

    rules = [
        (missing(key), "MISSING_BUSINESS_KEY"),
        (
            F.col("_corrupt_record").isNotNull(),
            "CORRUPT_CSV_RECORD"
        )
    ]

    conversions = []

    if name == "customers":
        df = add_date(df, "registration_date")
        conversions.append("registration_date")

        for column in ["customer_name", "email", "city"]:
            rules.append(
                (missing(column), f"MISSING_{column.upper()}")
            )

        rules.extend([
            (
                invalid_date("registration_date"),
                "INVALID_REGISTRATION_DATE"
            ),
            (
                invalid_enum(
                    "customer_segment",
                    ["REGULAR", "PREMIUM", "NEW"]
                ),
                "INVALID_CUSTOMER_SEGMENT"
            )
        ])

    elif name == "products":
        df = add_number(
            df, "list_price", "DECIMAL(12,2)"
        )
        df = df.withColumn(
            "active_flag_parsed",
            F.expr("try_cast(active_flag AS BOOLEAN)")
        )

        conversions.extend(["list_price", "active_flag"])

        for column in ["product_name", "category", "brand"]:
            rules.append(
                (missing(column), f"MISSING_{column.upper()}")
            )

        rules.extend([
            (
                F.col("list_price_parsed").isNull()
                | (F.col("list_price_parsed") <= 0),
                "INVALID_LIST_PRICE"
            ),
            (
                F.col("active_flag_parsed").isNull(),
                "INVALID_ACTIVE_FLAG"
            )
        ])

    elif name == "orders":
        df = add_date(df, "order_date")
        df = add_number(df, "quantity", "INT")
        df = add_number(
            df, "unit_price", "DECIMAL(12,2)"
        )
        df = add_number(
            df, "discount", "DECIMAL(14,2)"
        )

        conversions.extend([
            "order_date", "quantity",
            "unit_price", "discount"
        ])

        for column in [
            "order_id", "customer_id",
            "product_id", "city"
        ]:
            rules.append(
                (missing(column), f"MISSING_{column.upper()}")
            )

        gross = (
            F.col("quantity_parsed")
            * F.col("unit_price_parsed")
        )

        rules.extend([
            (
                invalid_date("order_date"),
                "INVALID_ORDER_DATE"
            ),
            (
                F.col("quantity_parsed").isNull()
                | ~F.col("quantity").rlike(r"^\d+$")
                | (F.col("quantity_parsed") <= 0),
                "INVALID_QUANTITY"
            ),
            (
                F.col("unit_price_parsed").isNull()
                | (F.col("unit_price_parsed") <= 0),
                "INVALID_UNIT_PRICE"
            ),
            (
                F.col("discount_parsed").isNull()
                | (F.col("discount_parsed") < 0)
                | (F.col("discount_parsed") > gross),
                "INVALID_DISCOUNT"
            ),
            (
                invalid_enum(
                    "channel", ["WEBSITE", "MOBILE"]
                ),
                "INVALID_CHANNEL"
            )
        ])

        customers = masters["customers"].select(
            "customer_id"
        ).withColumn("_customer_found", F.lit(True))

        products = masters["products"].select(
            "product_id"
        ).withColumn("_product_found", F.lit(True))

        df = (
            df.join(customers, "customer_id", "left")
            .join(products, "product_id", "left")
        )

        rules.extend([
            (
                ~missing("customer_id")
                & F.col("_customer_found").isNull(),
                "UNMATCHED_CUSTOMER_ID"
            ),
            (
                ~missing("product_id")
                & F.col("_product_found").isNull(),
                "UNMATCHED_PRODUCT_ID"
            )
        ])

    elif name == "payments":
        df = add_date(df, "payment_date")
        df = add_number(
            df, "payment_amount", "DECIMAL(14,2)"
        )

        conversions.extend([
            "payment_date", "payment_amount"
        ])

        rules.extend([
            (missing("order_id"), "MISSING_ORDER_ID"),
            (
                invalid_date("payment_date"),
                "INVALID_PAYMENT_DATE"
            ),
            (
                F.col("payment_amount_parsed").isNull()
                | (F.col("payment_amount_parsed") < 0),
                "INVALID_PAYMENT_AMOUNT"
            ),
            (
                invalid_enum(
                    "payment_status",
                    ["SUCCESS", "FAILED", "PENDING", "REFUNDED"]
                ),
                "INVALID_PAYMENT_STATUS"
            ),
            (
                invalid_enum(
                    "payment_method",
                    ["UPI", "CARD", "NET_BANKING", "COD"]
                ),
                "INVALID_PAYMENT_METHOD"
            )
        ])

    elif name == "deliveries":
        df = add_date(df, "dispatch_date")
        df = add_date(df, "delivery_date")

        conversions.extend([
            "dispatch_date", "delivery_date"
        ])

        rules.extend([
            (missing("order_id"), "MISSING_ORDER_ID"),
            (
                invalid_enum(
                    "delivery_status",
                    ["DELIVERED", "IN_TRANSIT",
                     "PENDING", "RETURNED"]
                ),
                "INVALID_DELIVERY_STATUS"
            ),
            (
                invalid_date("dispatch_date", False),
                "INVALID_DISPATCH_DATE"
            ),
            (
                invalid_date("delivery_date", False),
                "INVALID_DELIVERY_DATE"
            ),
            (
                (F.col("delivery_status") != "PENDING")
                & missing("dispatch_date"),
                "MISSING_REQUIRED_DISPATCH_DATE"
            ),
            (
                F.col("delivery_status").isin(
                    "DELIVERED", "RETURNED"
                ) & missing("delivery_date"),
                "MISSING_REQUIRED_DELIVERY_DATE"
            ),
            (
                F.col("delivery_date_parsed")
                < F.col("dispatch_date_parsed"),
                "INVALID_DELIVERY_CHRONOLOGY"
            ),
            (
                missing("courier_partner"),
                "MISSING_COURIER_PARTNER"
            )
        ])

    # Preserve every applicable rejection reason.
    df = df.withColumn(
        "rejection_reason",
        F.concat_ws(
            "|",
            *[
                F.when(condition, F.lit(reason))
                for condition, reason in rules
            ]
        )
    )

    # Prefer valid rows when duplicate keys contain
    # conflicting records. Use raw content as a stable
    # secondary ordering criterion.
    window = Window.partitionBy(key).orderBy(
        F.length("rejection_reason").asc(),
        F.col("raw_record").asc()
    )

    df = df.withColumn(
        "_duplicate_rank",
        F.row_number().over(window)
    )

    df = df.withColumn(
        "rejection_reason",
        F.concat_ws(
            "|",
            F.when(
                F.length("rejection_reason") > 0,
                F.col("rejection_reason")
            ),
            F.when(
                ~missing(key)
                & (F.col("_duplicate_rank") > 1),
                F.lit("DUPLICATE_BUSINESS_KEY")
            )
        )
    ).cache()

    rejected = df.filter(
        F.length("rejection_reason") > 0
    ).select(
        *SOURCE_COLUMNS[name],
        "source_file",
        "_corrupt_record",
        "raw_record",
        "rejection_reason"
    )

    clean = df.filter(
        F.length("rejection_reason") == 0
    )

    for column in conversions:
        clean = clean.drop(column).withColumnRenamed(
            f"{column}_parsed", column
        )

    clean = clean.select(
        *SOURCE_COLUMNS[name], "source_file"
    )

    if name == "orders":
        clean = (
            clean.withColumn(
                "gross_amount",
                (F.col("quantity") * F.col("unit_price"))
                .cast("decimal(18,2)")
            )
            .withColumn(
                "net_sales",
                (F.col("gross_amount") - F.col("discount"))
                .cast("decimal(18,2)")
            )
            .withColumn(
                "order_month",
                F.date_format("order_date", "yyyy-MM")
            )
        )

    if name == "deliveries":
        clean = clean.withColumn(
            "delivery_duration_days",
            F.datediff("delivery_date", "dispatch_date")
        )

    return clean, rejected, df


def write_csv_report(filename, rows):
    with (REPORTS_DIR / filename).open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    spark = create_spark("QuickCart-M2-Cleansing")
    start = time.perf_counter()

    summaries = []
    reasons = []
    masters = {}
    cached_frames = []

    try:
        sources = load_sources(spark)

        print("=" * 85)
        print("QUICKCART - M2 DATA CLEANSING")
        print("=" * 85)

        for name in [
            "customers", "products", "orders",
            "payments", "deliveries"
        ]:
            clean, rejected, classified = cleanse_dataset(
                name, sources[name], masters
            )

            cached_frames.append(classified)

            source_count = sources[name].count()
            clean_count = clean.count()
            rejected_count = rejected.count()

            duplicate_count = rejected.filter(
                F.col("rejection_reason").contains(
                    "DUPLICATE_BUSINESS_KEY"
                )
            ).count()

            key = BUSINESS_KEYS[name]

            unique_count = clean.select(key).distinct().count()

            assert source_count == clean_count + rejected_count
            assert clean_count == unique_count

            clean.write.mode("overwrite").parquet(
                str(CLEANED_DIR / name)
            )

            rejected.write.mode("overwrite").parquet(
                str(REJECTED_DIR / name)
            )

            if name in ["customers", "products"]:
                masters[name] = spark.read.parquet(
                    str(CLEANED_DIR / name)
                )

            summaries.append({
                "dataset": name,
                "source_records": source_count,
                "clean_records": clean_count,
                "rejected_records": rejected_count,
                "duplicate_rejections": duplicate_count,
                "reconciliation_status": "PASS"
            })

            grouped = (
                rejected.select(
                    F.explode(
                        F.split("rejection_reason", r"\|")
                    ).alias("reason")
                )
                .groupBy("reason")
                .count()
                .orderBy("reason")
                .collect()
            )

            for row in grouped:
                reasons.append({
                    "dataset": name,
                    "rejection_reason": row["reason"],
                    "affected_records": row["count"]
                })

            print(
                f"{name:12} "
                f"Source={source_count:>8,} "
                f"Clean={clean_count:>8,} "
                f"Rejected={rejected_count:>6,} "
                "PASS"
            )

            classified.unpersist()

        write_csv_report(
            "cleansing_summary.csv", summaries
        )

        if reasons:
            write_csv_report(
                "rejection_reason_summary.csv", reasons
            )

        print("-" * 85)

        for field in [
            "source_records",
            "clean_records",
            "rejected_records",
            "duplicate_rejections"
        ]:
            total = sum(r[field] for r in summaries)
            print(f"{field}: {total:,}")

        print("Reconciliation checks: 5/5 PASS")
        print(
            "Elapsed seconds:",
            round(time.perf_counter() - start, 2)
        )
        print("M2 Cleansing Result: PASS")
        print("=" * 85)

    finally:
        for df in cached_frames:
            df.unpersist()

        spark.stop()


if __name__ == "__main__":
    main()
