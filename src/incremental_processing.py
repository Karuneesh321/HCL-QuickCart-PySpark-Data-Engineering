import json
import time
import os

from pyspark.sql import functions as F

from spark_utils import (
    create_spark, CURATED_DIR,
    INCREMENTAL_DIR, REPORTS_DIR
)

from ingestion import read_source
from cleansing import cleanse_dataset
from integration import (
    load_cleaned, integrate,
    sales_metrics, write_report
)

OUTPUT = CURATED_DIR / "incremental_snapshot"
CHECKPOINT = OUTPUT / "checkpoint.json"

KEYS = {
    "orders": "order_line_id",
    "payments": "payment_id",
    "deliveries": "delivery_id"
}


def get_source_directory():
    matches = list(INCREMENTAL_DIR.rglob("orders.csv"))

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one incremental orders.csv: {matches}"
        )

    return matches[0].parent


def load_state(spark):
    base = load_cleaned(spark)

    if CHECKPOINT.exists():
        state = json.loads(CHECKPOINT.read_text())

        for name in KEYS:
            base[name] = spark.read.parquet(
                str(OUTPUT / state["snapshot"] / name)
            )

        watermark = state["watermark"]

    else:
        watermark = str(
            base["orders"].agg(
                F.max("order_date")
            ).first()[0]
        )

    print("Current watermark:", watermark)

    return base, watermark


def prepare_batch(spark, base, watermark):
    source_dir = get_source_directory()

    accepted = {}
    rejected = {}
    reports = []

    for name, key in KEYS.items():
        raw = read_source(spark, name, source_dir)

        masters = {
            "customers": base["customers"],
            "products": base["products"]
        } if name == "orders" else None

        clean, quarantine, classified = cleanse_dataset(
            name, raw, masters
        )

        clean = clean.cache()
        quarantine = quarantine.cache()

        raw_count = raw.count()
        clean_count = clean.count()
        rejected_count = quarantine.count()

        assert raw_count == clean_count + rejected_count

        if name == "orders":
            eligible = clean.filter(
                F.col("order_date") > F.lit(watermark)
            )
        else:
            eligible = clean.join(
                accepted["orders"].select(
                    "order_id"
                ).distinct(),
                "order_id",
                "left_semi"
            )

        new = eligible.join(
            base[name].select(key).distinct(),
            key,
            "left_anti"
        ).cache()

        accepted[name] = new
        rejected[name] = quarantine

        new_count = new.count()

        reports.append({
            "dataset": name,
            "source_records": raw_count,
            "valid_records": clean_count,
            "rejected_records": rejected_count,
            "new_records": new_count,
            "valid_not_loaded": clean_count - new_count
        })

        print(
            f"{name}: source={raw_count}, "
            f"rejected={rejected_count}, "
            f"new={new_count}"
        )

        classified.unpersist()

    return accepted, rejected, reports


def merge_batch(base, accepted):
    cumulative = dict(base)

    for name, key in KEYS.items():
        old_count = base[name].count()
        new_count = accepted[name].count()

        merged = base[name].unionByName(
            accepted[name]
        ).cache()

        actual = merged.count()
        unique = merged.select(key).distinct().count()

        assert actual == old_count + new_count
        assert actual == unique

        cumulative[name] = merged

        print(
            f"{name}: {old_count} + {new_count} "
            f"= {actual}, duplicates=0, PASS"
        )

    return cumulative


def validate_cumulative(base, accepted, cumulative, fact):
    before = sales_metrics(base["orders"])
    batch = sales_metrics(accepted["orders"])
    after = sales_metrics(fact)

    checks = []

    for metric in before:
        expected = before[metric] + (batch[metric] or 0)
        actual = after[metric]

        checks.append({
            "check": metric,
            "before": before[metric],
            "incremental": batch[metric] or 0,
            "expected": expected,
            "actual": actual,
            "status": "PASS" if expected == actual else "FAIL"
        })

    unique = fact.select(
        "order_line_id"
    ).distinct().count()

    assert unique == after["records"]

    assert fact.filter(
        F.col("customer_name").isNull()
        | F.col("product_name").isNull()
    ).count() == 0

    for row in checks:
        print(
            f'{row["check"]}: '
            f'{row["expected"]} -> '
            f'{row["actual"]}, {row["status"]}'
        )

    assert all(
        r["status"] == "PASS" for r in checks
    ), "Incremental financial reconciliation failed"

    print("Incremental financial checks: 4/4 PASS")
    print("Duplicate order lines: 0")
    print("Missing master references: 0")

    return checks


def save_snapshot(cumulative, fact, payments,
                  deliveries, rejected):
    import uuid

    snapshot = "snapshot_" + uuid.uuid4().hex[:12]
    destination = OUTPUT / snapshot

    outputs = {
        name: cumulative[name] for name in KEYS
    }

    outputs.update({
        "integrated_sales": fact,
        "payment_order_summary": payments,
        "delivery_order_summary": deliveries
    })

    for name, df in rejected.items():
        outputs[f"rejected_{name}"] = df

    for name, df in outputs.items():
        writer = df.write.mode("errorifexists")

        if name == "integrated_sales":
            writer = writer.partitionBy("order_month")

        writer.parquet(str(destination / name))

        readback = df.sparkSession.read.parquet(
            str(destination / name)
        ).select(*df.columns)

        assert readback.count() == df.count()

        if name == "integrated_sales":
            assert sales_metrics(readback) == sales_metrics(df)

        if name in KEYS:
            assert readback.select(
                KEYS[name]
            ).distinct().count() == readback.count()

        print(f"{name}: SAVED, readback PASS")

    return snapshot


def update_checkpoint(snapshot, watermark, cumulative):
    state = {
        "snapshot": snapshot,
        "watermark": watermark,
        "counts": {
            name: cumulative[name].count()
            for name in KEYS
        }
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)

    temporary = CHECKPOINT.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(state, indent=4) + "\n",
        encoding="utf-8"
    )

    os.replace(temporary, CHECKPOINT)

    print("Checkpoint committed successfully")
    print("New watermark:", watermark)


def main():
    spark = create_spark("QuickCart-A2-Incremental")
    start = time.perf_counter()

    try:
        print("=" * 70)
        print("QUICKCART - A2 INCREMENTAL PROCESSING")
        print("=" * 70)

        base, watermark = load_state(spark)

        accepted, rejected, reports = prepare_batch(
            spark, base, watermark
        )

        cumulative = merge_batch(base, accepted)

        fact, payments, deliveries = integrate(cumulative)
        fact = fact.cache()

        checks = validate_cumulative(
            base, accepted, cumulative, fact
        )

        new_records = sum(
            row["new_records"] for row in reports
        )

        if new_records > 0:
            snapshot = save_snapshot(
                cumulative, fact, payments,
                deliveries, rejected
            )

            new_watermark = str(
                cumulative["orders"].agg(
                    F.max("order_date")
                ).first()[0]
            )

            update_checkpoint(
                snapshot, new_watermark, cumulative
            )

        else:
            print("No new eligible records")
            print("Existing snapshot preserved")
            print("Watermark unchanged:", watermark)

        write_report(
            "incremental_batch_summary.csv", reports
        )

        write_report(
            "incremental_validation.csv", checks
        )

        print("Total new records:", new_records)
        print("Cumulative order lines:", fact.count())
        print("Elapsed seconds:",
              round(time.perf_counter() - start, 2))
        print("A2 Incremental Processing Result: PASS")
        print("=" * 70)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
