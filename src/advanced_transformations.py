
from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def calculate_sales_metrics(df: DataFrame) -> DataFrame:
    """
    M4: Calculate gross amount, discount amount and net sales.
    
    Expected columns:
    quantity, unit_price, discount
    """

    result = (
        df
        .withColumn(
            "gross_amount",
            F.col("quantity").cast("double") *
            F.col("unit_price").cast("double")
        )
        .withColumn(
            "discount_amount",
            F.col("discount").cast("double")
        )
        .withColumn(
            "net_sales",
            F.col("gross_amount") - F.col("discount_amount")
        )
    )

    return result


if __name__ == "__main__":
    print("M4 Advanced Transformations module loaded.")
