import csv
import random
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
from faker import Faker

SEED = 42
random.seed(SEED)
Faker.seed(SEED)
fake = Faker("en_IN")

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INCREMENTAL = ROOT / "data" / "incremental"
REPORTS = ROOT / "data" / "reports"

for folder in (RAW, INCREMENTAL, REPORTS):
    folder.mkdir(parents=True, exist_ok=True)

CITIES = [
    "Bengaluru", "Mumbai", "Delhi", "Chennai",
    "Hyderabad", "Pune", "Kolkata", "Ahmedabad"
]

CATEGORIES = [
    "Electronics", "Fashion", "Home",
    "Grocery", "Sports", "Beauty", "Books"
]

BASE_DATE = datetime(2026, 1, 1)
issues = defaultdict(int)


def save_csv(folder, filename, rows):
    path = folder / filename
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"{filename:<25} {len(rows):>10,} records")
    return len(rows)


def generate_customers():
    return [
        {
            "customer_id": f"CUST{i:06d}",
            "customer_name": fake.name(),
            "email": f"customer{i}@example.com",
            "city": random.choice(CITIES),
            "customer_segment": random.choice(
                ["REGULAR", "PREMIUM", "NEW"]
            ),
            "registration_date": (
                BASE_DATE - timedelta(days=random.randint(1, 1000))
            ).date().isoformat()
        }
        for i in range(1, 10001)
    ]


def generate_products():
    return [
        {
            "product_id": f"PROD{i:05d}",
            "product_name": f"Product {i}",
            "category": random.choice(CATEGORIES),
            "brand": f"Brand {random.randint(1, 50)}",
            "list_price": round(random.uniform(100, 25000), 2),
            "active_flag": True
        }
        for i in range(1, 1001)
    ]


def generate_orders(customers, products, count, start, incremental=False):
    rows = []

    for i in range(start, start + count):
        customer = random.choice(customers)
        product = random.choice(products)

        quantity = random.randint(1, 5)
        price = product["list_price"]
        gross = round(quantity * price, 2)

        if incremental:
            order_date = datetime(2026, 12, 25)
        else:
            order_date = BASE_DATE + timedelta(
                days=random.randint(0, 357)
            )

        rows.append({
            "order_id": f"ORD{i:08d}",
            "order_line_id": f"LINE{i:08d}",
            "order_date": order_date.date().isoformat(),
            "customer_id": customer["customer_id"],
            "product_id": product["product_id"],
            "quantity": quantity,
            "unit_price": price,
            "discount": round(gross * random.uniform(0, 0.20), 2),
            "channel": random.choice(["WEBSITE", "MOBILE"]),
            "city": random.choices(
                CITIES, weights=[55, 10, 10, 5, 5, 5, 5, 5]
            )[0]
        })

    return rows


def generate_payments(orders, count, start=1):
    rows = []

    for i, order in enumerate(random.sample(orders, count), start):
        net = round(
            order["quantity"] * order["unit_price"]
            - order["discount"], 2
        )

        rows.append({
            "payment_id": f"PAY{i:08d}",
            "order_id": order["order_id"],
            "payment_date": order["order_date"],
            "payment_method": random.choice(
                ["UPI", "CARD", "NET_BANKING", "COD"]
            ),
            "payment_amount": net,
            "payment_status": random.choices(
                ["SUCCESS", "FAILED", "PENDING", "REFUNDED"],
                weights=[88, 5, 5, 2]
            )[0]
        })

    return rows


def generate_deliveries(orders, count, start=1):
    rows = []

    for i, order in enumerate(random.sample(orders, count), start):
        dispatch = datetime.fromisoformat(order["order_date"])
        dispatch += timedelta(days=random.randint(1, 3))

        status = random.choices(
            ["DELIVERED", "IN_TRANSIT", "PENDING", "RETURNED"],
            weights=[85, 8, 5, 2]
        )[0]

        delivery = dispatch + timedelta(days=random.randint(1, 7))

        rows.append({
            "delivery_id": f"DEL{i:08d}",
            "order_id": order["order_id"],
            "dispatch_date": (
                "" if status == "PENDING"
                else dispatch.date().isoformat()
            ),
            "delivery_date": (
                delivery.date().isoformat()
                if status in ["DELIVERED", "RETURNED"]
                else ""
            ),
            "delivery_status": status,
            "courier_partner": random.choice(
                ["BlueDart", "Delhivery", "DTDC", "Ekart"]
            )
        })

    return rows


def inject_issues(orders, customers, products, payments, deliveries):
    # Non-overlapping order corruption scenarios.
    selected = random.sample(range(len(orders)), 800)

    scenarios = [
        ("missing_customer_id", "customer_id", ""),
        ("unmatched_customer_id", "customer_id", "CUST999999"),
        ("unmatched_product_id", "product_id", "PROD99999"),
        ("invalid_quantity", "quantity", -2),
        ("invalid_unit_price", "unit_price", -100),
        ("invalid_discount", "discount", 9999999),
        ("malformed_order_date", "order_date", "invalid-date"),
        ("invalid_channel", "channel", "UNKNOWN")
    ]

    for j, (issue, field, value) in enumerate(scenarios):
        for index in selected[j * 100:(j + 1) * 100]:
            orders[index][field] = value
            issues[issue] += 1

    # Exact duplicate order-line records.
    for order in random.sample(orders, 200):
        orders.append(order.copy())
        issues["duplicate_order_line"] += 1

    # Duplicate master records.
    for customer in random.sample(customers, 20):
        customers.append(customer.copy())
        issues["duplicate_customer"] += 1

    for product in random.sample(products, 10):
        products.append(product.copy())
        issues["duplicate_product"] += 1

    # Unmatched payment records.
    for payment in random.sample(payments, 100):
        payment["order_id"] = "ORD99999999"
        issues["unmatched_payment"] += 1

    # Multiple payment attempts per order.
    for i, payment in enumerate(random.sample(payments, 200), 1):
        attempt = payment.copy()
        attempt["payment_id"] = f"RETRY{i:08d}"
        attempt["payment_status"] = "FAILED"
        payments.append(attempt)
        issues["additional_payment_attempt"] += 1

    # Unmatched deliveries.
    for delivery in random.sample(deliveries, 100):
        delivery["order_id"] = "ORD88888888"
        issues["unmatched_delivery"] += 1

    # Invalid delivery chronology.
    delivered = [
        d for d in deliveries
        if d["delivery_status"] == "DELIVERED"
    ]

    for delivery in random.sample(delivered, 50):
        delivery["delivery_date"] = "2025-01-01"
        issues["invalid_delivery_chronology"] += 1


def main():
    print("=" * 60)
    print("QUICKCART - DATASET GENERATION")
    print(f"Random seed: {SEED}")
    print("=" * 60)

    customers = generate_customers()
    products = generate_products()

    orders = generate_orders(
        customers, products, 100000, 1
    )

    payments = generate_payments(orders, 95000)
    deliveries = generate_deliveries(orders, 90000)

    # Create a clean second batch before corrupting base data.
    new_orders = generate_orders(
        customers, products, 5000, 100001, incremental=True
    )

    new_payments = generate_payments(
        new_orders, 4750, start=100001
    )

    new_deliveries = generate_deliveries(
        new_orders, 4500, start=100001
    )

    inject_issues(
        orders, customers, products, payments, deliveries
    )

    print("\nBASE DATASETS")

    total = 0
    for filename, rows in [
        ("customers.csv", customers),
        ("products.csv", products),
        ("orders.csv", orders),
        ("payments.csv", payments),
        ("deliveries.csv", deliveries)
    ]:
        total += save_csv(RAW, filename, rows)

    print(f"Total base records: {total:,}")

    print("\nINCREMENTAL BATCH")

    for filename, rows in [
        ("orders.csv", new_orders),
        ("payments.csv", new_payments),
        ("deliveries.csv", new_deliveries)
    ]:
        save_csv(INCREMENTAL, filename, rows)

    print("\nINJECTED SCENARIOS")

    for issue, count in issues.items():
        print(f"{issue:<35} {count:>6,}")

    save_csv(
        REPORTS,
        "dataset_generation_report.csv",
        [
            {"scenario": issue, "count": count}
            for issue, count in issues.items()
        ]
    )

    print(f"\nTotal injected scenarios: {sum(issues.values()):,}")
    print("Dataset generation: SUCCESS")
    print("=" * 60)


if __name__ == "__main__":
    main()
