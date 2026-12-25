"""Build grain-safe executive dashboard extracts from the full-refresh Parquet fact."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "data" / "curated" / "integrated_sales"
DEFAULT_OUTPUT = ROOT / "reports" / "dashboard"


def build_reports(source: Path = DEFAULT_SOURCE, output: Path = DEFAULT_OUTPUT) -> dict:
    fact = pd.read_parquet(source)
    required = {"order_id", "order_line_id", "order_date", "quantity", "unit_price", "discount", "net_sales"}
    missing = required - set(fact.columns)
    if missing:
        raise ValueError(f"Integrated sales is missing required columns: {sorted(missing)}")
    if fact["order_line_id"].duplicated().any():
        raise ValueError("order_line_id is not unique in integrated_sales")

    fact["order_date"] = pd.to_datetime(fact["order_date"], errors="coerce")
    fact["gross_amount"] = pd.to_numeric(fact.get("gross_amount", fact["quantity"] * fact["unit_price"]), errors="coerce")
    fact["discount"] = pd.to_numeric(fact["discount"], errors="coerce").fillna(0)
    fact["net_sales"] = pd.to_numeric(fact["net_sales"], errors="coerce")
    fact["order_month"] = fact["order_date"].dt.to_period("M").astype(str)

    # Integrated order-level attributes are repeated by design. Collapse to one row/order before use.
    order_columns = [c for c in ["order_id", "order_date", "customer_id", "customer_name", "payment_status", "payment_missing", "delivery_status", "delivery_missing", "dispatch_date", "delivery_date", "delivery_duration_days", "channel"] if c in fact]
    orders = fact[order_columns].sort_values("order_date").drop_duplicates("order_id", keep="first").copy()
    for col in ["dispatch_date", "delivery_date"]:
        if col in orders:
            orders[col] = pd.to_datetime(orders[col], errors="coerce")
    if "delivery_duration_days" not in orders and {"dispatch_date", "delivery_date"} <= set(orders):
        orders["delivery_duration_days"] = (orders["delivery_date"] - orders["dispatch_date"]).dt.days

    output.mkdir(parents=True, exist_ok=True)
    fact.to_csv(output / "order_line_fact.csv", index=False)
    orders.to_csv(output / "order_summary.csv", index=False)
    daily = fact.groupby(fact.order_date.dt.date, dropna=False).agg(order_lines=("order_line_id", "count"), orders=("order_id", "nunique"), gross_sales=("gross_amount", "sum"), discounts=("discount", "sum"), net_sales=("net_sales", "sum")).reset_index(names="order_date")
    monthly = fact.groupby("order_month", dropna=False).agg(order_lines=("order_line_id", "count"), orders=("order_id", "nunique"), gross_sales=("gross_amount", "sum"), discounts=("discount", "sum"), net_sales=("net_sales", "sum")).reset_index()
    daily.to_csv(output / "daily_sales.csv", index=False)
    monthly.to_csv(output / "monthly_sales.csv", index=False)
    for col, filename in [("category", "category_revenue.csv"), ("channel", "channel_revenue.csv")]:
        if col in fact:
            fact.groupby(col, dropna=False).agg(order_lines=("order_line_id", "count"), net_sales=("net_sales", "sum")).reset_index().sort_values("net_sales", ascending=False).to_csv(output / filename, index=False)
    if "product_name" in fact:
        fact.groupby([c for c in ["product_id", "product_name"] if c in fact], dropna=False).agg(order_lines=("order_line_id", "count"), units=("quantity", "sum"), net_sales=("net_sales", "sum")).reset_index().sort_values("net_sales", ascending=False).head(10).to_csv(output / "top_products.csv", index=False)
    customer_keys = [c for c in ["customer_id", "customer_name"] if c in fact]
    fact.groupby(customer_keys, dropna=False).agg(orders=("order_id", "nunique"), order_lines=("order_line_id", "count"), net_sales=("net_sales", "sum")).reset_index().sort_values("net_sales", ascending=False).head(10).to_csv(output / "top_customers.csv", index=False)
    if "payment_status" in orders:
        orders.payment_status.fillna("MISSING").value_counts(dropna=False).rename_axis("payment_status").reset_index(name="orders").to_csv(output / "payment_status.csv", index=False)
    if "delivery_status" in orders:
        orders.delivery_status.fillna("MISSING").value_counts(dropna=False).rename_axis("delivery_status").reset_index(name="orders").to_csv(output / "delivery_status.csv", index=False)
    delivered = orders.loc[orders.get("delivery_duration_days", pd.Series(index=orders.index, dtype=float)).notna(), "delivery_duration_days"]
    unmatched_payments = len(pd.read_parquet(ROOT / "data" / "curated" / "unmatched_payments"))
    unmatched_deliveries = len(pd.read_parquet(ROOT / "data" / "curated" / "unmatched_deliveries"))

    m = {"orders": int(fact.order_id.nunique()), "order_lines": int(len(fact)), "gross_sales": float(fact.gross_amount.sum()), "discounts": float(fact.discount.sum()), "net_sales": float(fact.net_sales.sum()), "unique_order_lines": int(fact.order_line_id.nunique()), "duplicate_order_lines": int(fact.order_line_id.duplicated().sum()), "orders_missing_payment": int(orders.get("payment_missing", pd.Series(False, index=orders.index)).fillna(False).astype(bool).sum()), "orders_missing_delivery": int(orders.get("delivery_missing", pd.Series(False, index=orders.index)).fillna(False).astype(bool).sum()), "unmatched_payment_records": unmatched_payments, "unmatched_delivery_records": unmatched_deliveries, "avg_delivery_days": float(delivered.mean()) if len(delivered) else None, "source": str(source.relative_to(ROOT) if source.is_relative_to(ROOT) else source), "grain": "one row per order_line_id; order-level measures use one row per order_id"}
    (output / "dashboard_metrics.json").write_text(json.dumps(m, indent=2), encoding="utf-8")

    # Existing execution reports are the validation authority, rather than values
    # copied into this module. This keeps the gate aligned with the project run.
    integration = pd.read_csv(ROOT / "data" / "reports" / "integration_validation.csv").set_index("check")
    reconciliation = pd.read_csv(ROOT / "data" / "reports" / "integration_reconciliation.csv").set_index("metric")
    expected = {name: float(integration.loc[name, "expected"]) for name in integration.index}
    observed = {name: float(integration.loc[name, "actual"]) for name in integration.index}
    rec = {name: int(reconciliation.loc[name, "count"]) for name in reconciliation.index}
    checks = [
        ("Order-line count vs integration report", observed["Order-line count preserved"], m["order_lines"]),
        ("Unique order lines vs integration report", observed["Unique order lines"], m["unique_order_lines"]),
        ("Gross sales vs integration report", expected["Gross sales preserved"], round(m["gross_sales"], 2)),
        ("Discount vs integration report", expected["Discount preserved"], round(m["discounts"], 2)),
        ("Net sales vs integration report", expected["Net sales preserved"], round(m["net_sales"], 2)),
        ("Missing payment orders vs reconciliation", rec["orders_missing_payments"], m["orders_missing_payment"]),
        ("Missing delivery orders vs reconciliation", rec["orders_missing_deliveries"], m["orders_missing_delivery"]),
        ("Unmatched payment records vs reconciliation", rec["unmatched_payment_records"], len(pd.read_parquet(ROOT / "data" / "curated" / "unmatched_payments"))),
        ("Unmatched delivery records vs reconciliation", rec["unmatched_delivery_records"], len(pd.read_parquet(ROOT / "data" / "curated" / "unmatched_deliveries"))),
    ]
    validation = pd.DataFrame([{"check": n, "expected": e, "actual": a, "status": "PASS" if e == a else "FAIL"} for n, e, a in checks])
    validation.to_csv(output / "dashboard_validation.csv", index=False)
    if (validation.status != "PASS").any():
        raise AssertionError("Dashboard validation failed; see dashboard_validation.csv")
    return m


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(build_reports(args.source, args.output), indent=2))
