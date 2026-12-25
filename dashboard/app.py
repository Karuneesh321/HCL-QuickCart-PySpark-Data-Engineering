from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "dashboard"

st.set_page_config(page_title="QuickCart Executive Dashboard", page_icon="🛒", layout="wide")
st.title("QuickCart | Executive Dashboard")
st.caption("Full-refresh accepted orders • Sales at order-line grain • Payment and delivery at order grain")

if not (REPORTS / "order_line_fact.csv").exists():
    st.error("Dashboard extracts are missing. Run python src/dashboard_reporting.py first.")
    st.stop()

@st.cache_data
def load():
    return (pd.read_csv(REPORTS / "order_line_fact.csv", parse_dates=["order_date"]),
            pd.read_csv(REPORTS / "order_summary.csv", parse_dates=["order_date"]),
            json.loads((REPORTS / "dashboard_metrics.json").read_text(encoding="utf-8")))

fact, order, all_metrics = load()
start, end = fact.order_date.min().date(), fact.order_date.max().date()
with st.sidebar:
    st.header("Filters")
    dates = st.date_input("Order date range", value=(start, end), min_value=start, max_value=end)
    channels = sorted(fact.channel.dropna().unique().tolist()) if "channel" in fact else []
    selected_channels = st.multiselect("Sales channel", channels, default=channels)

if isinstance(dates, tuple) and len(dates) == 2:
    lo, hi = pd.Timestamp(dates[0]), pd.Timestamp(dates[1])
else:
    lo = hi = pd.Timestamp(dates)
f = fact[fact.order_date.dt.normalize().between(lo, hi)].copy()
if selected_channels and "channel" in f:
    f = f[f.channel.isin(selected_channels)]
order_ids = f.order_id.unique()
o = order[order.order_id.isin(order_ids)].copy()
gross, discount, net = f.gross_amount.sum(), f.discount.sum(), f.net_sales.sum()

c = st.columns(5)
c[0].metric("Orders", f"{f.order_id.nunique():,}")
c[1].metric("Order lines", f"{len(f):,}")
c[2].metric("Gross sales", f"${gross:,.2f}")
c[3].metric("Discounts", f"${discount:,.2f}")
c[4].metric("Net sales", f"${net:,.2f}")

left, right = st.columns(2)
with left:
    st.subheader("Daily net sales")
    daily = f.assign(day=f.order_date.dt.date).groupby("day", as_index=False).net_sales.sum()
    st.plotly_chart(px.line(daily, x="day", y="net_sales", markers=True), width="stretch")
with right:
    st.subheader("Monthly net sales")
    monthly = f.assign(month=f.order_date.dt.to_period("M").astype(str)).groupby("month", as_index=False).net_sales.sum()
    st.plotly_chart(px.bar(monthly, x="month", y="net_sales"), width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Revenue by category")
    if "category" in f:
        category = f.groupby("category", as_index=False).net_sales.sum().sort_values("net_sales", ascending=False)
        st.plotly_chart(px.bar(category, x="category", y="net_sales"), width="stretch")
with right:
    st.subheader("Revenue by channel")
    if "channel" in f:
        channel = f.groupby("channel", as_index=False).net_sales.sum().sort_values("net_sales", ascending=False)
        st.plotly_chart(px.pie(channel, names="channel", values="net_sales", hole=.45), width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Top 10 products")
    if "product_name" in f:
        products = f.groupby("product_name", as_index=False).net_sales.sum().nlargest(10, "net_sales")
        st.plotly_chart(px.bar(products.sort_values("net_sales"), x="net_sales", y="product_name", orientation="h"), width="stretch")
with right:
    st.subheader("Top 10 customers")
    if "customer_name" in f:
        customers = f.groupby("customer_name", as_index=False).net_sales.sum().nlargest(10, "net_sales")
        st.plotly_chart(px.bar(customers.sort_values("net_sales"), x="net_sales", y="customer_name", orientation="h"), width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Payment status (orders)")
    if "payment_status" in o:
        st.plotly_chart(px.pie(o.fillna({"payment_status": "MISSING"}).payment_status.value_counts().rename_axis("status").reset_index(name="orders"), names="status", values="orders", hole=.4), width="stretch")
with right:
    st.subheader("Delivery status (orders)")
    if "delivery_status" in o:
        st.plotly_chart(px.bar(o.fillna({"delivery_status": "MISSING"}).delivery_status.value_counts().rename_axis("status").reset_index(name="orders"), x="status", y="orders"), width="stretch")

st.subheader("Delivery duration")
if "delivery_duration_days" in o:
    durations = pd.to_numeric(o.delivery_duration_days, errors="coerce").dropna()
    st.metric("Average delivery duration", f"{durations.mean():.2f} days" if len(durations) else "Unavailable")
    if len(durations):
        st.plotly_chart(px.histogram(durations.to_frame("days"), x="days", nbins=20), width="stretch")

st.subheader("Data quality and reconciliation")
q = st.columns(6)
q[0].metric("Orders missing payment", f"{int(o.get('payment_missing', pd.Series(False, index=o.index)).fillna(False).astype(bool).sum()):,}")
q[1].metric("Orders missing delivery", f"{int(o.get('delivery_missing', pd.Series(False, index=o.index)).fillna(False).astype(bool).sum()):,}")
q[2].metric("Unmatched payment rows", f"{all_metrics['unmatched_payment_records']:,}")
q[3].metric("Unmatched delivery rows", f"{all_metrics['unmatched_delivery_records']:,}")
q[4].metric("Duplicate order lines", f"{int(f.order_line_id.duplicated().sum()):,}")
q[5].metric("Net sales reconciliation", "PASS" if round(f.gross_amount.sum() - f.discount.sum(), 2) == round(f.net_sales.sum(), 2) else "CHECK")
st.caption("Unmatched row counts are full-refresh source reconciliation values; the date filter does not scope them. Payment and delivery amounts are not summed in this sales view.")
