from pyspark.sql import SparkSession
from pathlib import Path

spark = (
    SparkSession.builder
    .appName("QuickCart-Data-Inspection")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

folder = Path("data/curated/integrated_sales")

parquet_files = [
    str(file.resolve())
    for file in folder.glob("*.parquet")
]

if not parquet_files:
    raise FileNotFoundError("No Parquet files found in the integrated_sales folder.")

df = spark.read.parquet(*parquet_files)

print("\n========== DATASET SCHEMA ==========")
df.printSchema()

print("\n========== TOTAL RECORDS ==========")
print(df.count())

print("\n========== COLUMN NAMES ==========")
print(df.columns)

print("\n========== SAMPLE RECORDS ==========")
df.show(10, truncate=False)

spark.stop()