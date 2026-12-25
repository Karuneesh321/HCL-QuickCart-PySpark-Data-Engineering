import csv
import json

from spark_utils import REPORTS_DIR
from integration import write_report


def read_csv(name):
    with (REPORTS_DIR / name).open() as f:
        return list(csv.DictReader(f))


def main():
    first = read_csv(
        "incremental_first_run_summary.csv"
    )

    second = read_csv(
        "incremental_second_run_summary.csv"
    )

    first_fin = read_csv(
        "incremental_first_run_validation.csv"
    )

    second_fin = read_csv(
        "incremental_second_run_validation.csv"
    )

    checkpoint1 = json.loads(
        (REPORTS_DIR /
         "incremental_first_run_checkpoint.json").read_text()
    )

    checkpoint2 = json.loads(
        (REPORTS_DIR /
         "incremental_second_run_checkpoint.json").read_text()
    )

    results = []

    def check(name, expected, actual):
        status = "PASS" if expected == actual else "FAIL"

        results.append({
            "check": name,
            "expected": expected,
            "actual": actual,
            "status": status
        })

        print(f"{name}: {actual}, {status}")

    for row in second:
        check(
            f'{row["dataset"]}_replay_new_records',
            0, int(row["new_records"])
        )

    previous = {
        r["check"]: r["actual"] for r in first_fin
    }

    for row in second_fin:
        check(
            f'{row["check"]}_unchanged',
            previous[row["check"]],
            row["actual"]
        )

    check(
        "checkpoint_unchanged",
        checkpoint1, checkpoint2
    )

    check(
        "watermark_unchanged",
        checkpoint1["watermark"],
        checkpoint2["watermark"]
    )

    first_orders = next(
        r for r in first if r["dataset"] == "orders"
    )

    batch_orders = int(first_orders["new_records"])
    actual_orders = int(previous["records"])
    naive_orders = actual_orders + batch_orders

    print("\nNAIVE APPEND COUNTERFACTUAL")
    print("Projected naive append rows:", naive_orders)
    print("Actual safe rerun rows:", actual_orders)
    print("Potential duplicates prevented:", batch_orders)

    write_report("t08_investigation.csv", results)

    passed = sum(
        r["status"] == "PASS" for r in results
    )

    print(f"\nT08 checks: {passed}/{len(results)}")

    assert passed == len(results)

    print("T08 Investigation Result: PASS")


if __name__ == "__main__":
    main()
