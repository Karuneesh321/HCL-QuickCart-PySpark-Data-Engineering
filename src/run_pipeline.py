import argparse
import csv
import json
import os
import subprocess
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_config(path):
    with path.open(encoding="utf-8") as f:
        config = json.load(f)

    assert config["stages"], "No pipeline stages configured"

    for stage in config["stages"]:
        script = ROOT / stage["script"]

        if not script.is_file():
            raise FileNotFoundError(script)

    return config


def run_stage(stage, env, log_dir, run_id):
    name = stage["name"]
    script = ROOT / stage["script"]

    log_path = log_dir / f"{run_id}_{name}.log"

    start = time.perf_counter()

    print("\n" + "=" * 70, flush=True)
    print(f"STARTING: {name}", flush=True)
    print("=" * 70, flush=True)

    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [sys.executable, "-u", str(script)],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)

        return_code = process.wait()

    elapsed = round(time.perf_counter() - start, 2)

    status = "PASS" if return_code == 0 else "FAIL"

    print(f"{name}: {status} ({elapsed} seconds)")

    return {
        "run_id": run_id,
        "stage": name,
        "script": stage["script"],
        "status": status,
        "return_code": return_code,
        "elapsed_seconds": elapsed,
        "log_file": str(log_path.relative_to(ROOT))
    }


def write_execution_report(results, report_dir, run_id):
    report_dir.mkdir(parents=True, exist_ok=True)

    paths = [
        report_dir / "pipeline_execution_summary.csv",
        report_dir / f"pipeline_execution_{run_id}.csv"
    ]

    for path in paths:
        with path.open(
            "w", newline="", encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(
                f, fieldnames=list(results[0])
            )
            writer.writeheader()
            writer.writerows(results)

    print("\nExecution reports generated:")

    for path in paths:
        print(path.relative_to(ROOT))


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--config",
        default="config/pipeline_config.json"
    )

    args = parser.parse_args()

    config = load_config(ROOT / args.config)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    env = os.environ.copy()

    env["SPARK_MASTER"] = config["spark_master"]
    env["SPARK_SHUFFLE_PARTITIONS"] = str(
        config["shuffle_partitions"]
    )

    env["PYSPARK_PYTHON"] = sys.executable
    env["PYSPARK_DRIVER_PYTHON"] = sys.executable

    log_dir = ROOT / config["log_directory"]
    report_dir = ROOT / config["report_directory"]

    log_dir.mkdir(parents=True, exist_ok=True)

    results = []
    start = time.perf_counter()

    print("=" * 70)
    print(config["pipeline_name"])
    print("Run ID:", run_id)
    print("Spark master:", config["spark_master"])
    print("Shuffle partitions:", config["shuffle_partitions"])
    print("=" * 70)

    for stage in config["stages"]:
        result = run_stage(
            stage, env, log_dir, run_id
        )

        results.append(result)

        if result["status"] == "FAIL":
            print("Pipeline stopped after stage failure.")
            break

    write_execution_report(
        results, report_dir, run_id
    )

    passed = sum(
        r["status"] == "PASS" for r in results
    )

    total = len(config["stages"])

    print("\n" + "=" * 70)
    print("PIPELINE EXECUTION SUMMARY")
    print("=" * 70)

    for result in results:
        print(
            result["stage"],
            result["status"],
            result["elapsed_seconds"],
            "seconds"
        )

    print(f"Stages passed: {passed}/{total}")
    print("Total elapsed seconds:",
          round(time.perf_counter() - start, 2))

    if passed != total:
        print("Pipeline Result: FAIL")
        return 1

    print("Pipeline Result: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
