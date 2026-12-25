from pyspark.sql.types import (
    StructType, StructField, StringType
)

SOURCE_COLUMNS = {
    "customers": [
        "customer_id", "customer_name", "email",
        "city", "customer_segment", "registration_date"
    ],
    "products": [
        "product_id", "product_name", "category",
        "brand", "list_price", "active_flag"
    ],
    "orders": [
        "order_id", "order_line_id", "order_date",
        "customer_id", "product_id", "quantity",
        "unit_price", "discount", "channel", "city"
    ],
    "payments": [
        "payment_id", "order_id", "payment_date",
        "payment_method", "payment_amount", "payment_status"
    ],
    "deliveries": [
        "delivery_id", "order_id", "dispatch_date",
        "delivery_date", "delivery_status", "courier_partner"
    ]
}

RAW_SCHEMAS = {
    name: StructType([
        StructField(column, StringType(), True)
        for column in columns
    ])
    for name, columns in SOURCE_COLUMNS.items()
}

BUSINESS_KEYS = {
    "customers": "customer_id",
    "products": "product_id",
    "orders": "order_line_id",
    "payments": "payment_id",
    "deliveries": "delivery_id"
}

EXPECTED_COUNTS = {
    "customers": 10020,
    "products": 1010,
    "orders": 100200,
    "payments": 95200,
    "deliveries": 90000
}
