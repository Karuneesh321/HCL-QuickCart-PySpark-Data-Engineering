# QuickCart - ETL Execution Guide

## Prerequisites
- Python 3.11
- Java 17
- PySpark 3.5.3
- Git

## Environment Setup

    python3.11 -m venv venv
    source venv/bin/activate
    python -m pip install pyspark==3.5.3 pandas==2.2.3 numpy==1.26.4 pyarrow==18.1.0 faker==33.1.0 pytest==8.3.4

## macOS Java Configuration

    export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
    export PATH="$JAVA_HOME/bin:$PATH"
    export PYSPARK_PYTHON="$(which python)"
    export PYSPARK_DRIVER_PYTHON="$(which python)"
    export SPARK_LOCAL_IP=127.0.0.1

## Dataset Generation

    python src/generate_datasets.py

## Complete Base ETL Pipeline

    python src/run_pipeline.py --config config/pipeline_config.json

## Incremental Processing

    python src/incremental_processing.py

## Incremental Replay Testing

    python src/incremental_processing.py

A previously processed batch should introduce zero
additional records and preserve the checkpoint.

## Troubleshooting Investigations

    python src/investigate_t03.py
    python src/investigate_t06.py
    python src/investigate_t08.py

## Output Locations

| Output | Directory |
|---|---|
| Base source CSVs | data/raw/ |
| Incremental source CSVs | data/incremental/ |
| Cleaned Parquet | data/cleaned/ |
| Quarantined records | data/rejected/ |
| Integrated sales | data/curated/integrated_sales/ |
| Partitioned sales | data/curated/sales_partitioned/ |
| Incremental snapshots | data/curated/incremental_snapshot/ |
| Execution reports | data/reports/ |
| Execution logs | logs/ |
| Technical documentation | docs/ |
| Individual evidence | docs/screenshots/Deekshith/ |

## Important Notes
- Published incremental snapshots contain existing state.
- Running the published batch again should be a no-op.
- First-load testing requires an isolated fresh state.
- Do not delete the shared checkpoint for replay testing.
- T08 investigation uses the preserved execution reports.
- Full-refresh processing overwrites base outputs.
- Incremental processing preserves separate snapshots.
