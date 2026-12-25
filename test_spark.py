from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("QuickCart-Day5")
    .master("local[*]")
    .getOrCreate()
)

print("Spark started successfully!")
print("Spark Version:", spark.version)

data = [
    (1, "Laptop", 50000),
    (2, "Mobile", 25000),
    (3, "Tablet", 15000)
]

df = spark.createDataFrame(
    data,
    ["product_id", "product_name", "price"]
)

df.show()

spark.stop()