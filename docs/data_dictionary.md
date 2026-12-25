# QuickCart - Common Data Dictionary

## Orders

Grain: One order line.

| Column | Target Spark type |
|---|---|
| order_id | String |
| order_line_id | String |
| order_date | Date |
| customer_id | String |
| product_id | String |
| quantity | Integer |
| unit_price | Decimal(12,2) |
| discount | Decimal(14,2) |
| channel | String |
| city | String |

Business key: order_line_id.

## Customers

| Column | Target Spark type |
|---|---|
| customer_id | String |
| customer_name | String |
| email | String |
| city | String |
| customer_segment | String |
| registration_date | Date |

Business key: customer_id.

## Products

| Column | Target Spark type |
|---|---|
| product_id | String |
| product_name | String |
| category | String |
| brand | String |
| list_price | Decimal(12,2) |
| active_flag | Boolean |

Business key: product_id.

## Payments

| Column | Target Spark type |
|---|---|
| payment_id | String |
| order_id | String |
| payment_date | Date |
| payment_method | String |
| payment_amount | Decimal(14,2) |
| payment_status | String |

Business key: payment_id.

Multiple payment records per order are permitted.

## Deliveries

| Column | Target Spark type |
|---|---|
| delivery_id | String |
| order_id | String |
| dispatch_date | Date |
| delivery_date | Date |
| delivery_status | String |
| courier_partner | String |

Business key: delivery_id.

Pending deliveries may have missing dispatch dates.
Undelivered orders may have missing delivery dates.

## Allowed Categories

Channels:
- WEBSITE
- MOBILE

Customer segments:
- REGULAR
- PREMIUM
- NEW

Payment statuses:
- SUCCESS
- FAILED
- PENDING
- REFUNDED

Delivery statuses:
- DELIVERED
- IN_TRANSIT
- PENDING
- RETURNED

Payment methods:
- UPI
- CARD
- NET_BANKING
- COD

## Business Rules

- Required business keys must not be null or blank.
- Quantity must be a positive integer.
- Unit price must be greater than zero.
- Discount must be between zero and gross amount.
- Malformed dates must be quarantined.
- Delivery date must not precede dispatch date.
- Duplicate business keys must be investigated.
- Unmatched records must be retained for reconciliation.

## Derived Columns

- gross_amount = quantity * unit_price
- discount_amount = discount
- net_sales = gross_amount - discount_amount
- order_month = yyyy-MM
- delivery_duration_days = delivery_date - dispatch_date

## Integration Contract

The integrated sales fact must preserve one row per
accepted order_line_id.

Customer and product masters must have unique keys
before joining.

Payment and delivery records must be summarized at
order_id grain before joining with order lines.

Unmatched customer, product, payment and delivery
records must be available for reconciliation.

Order-level payment amounts must not be summed across
multiple order lines without correcting for grain.

Raw ingestion should preserve original values before
casting to the target Spark types, enabling malformed
records to be quarantined with rejection reasons.

## Storage Contract

- Raw inputs: data/raw/
- Incremental inputs: data/incremental/
- Clean outputs: data/cleaned/
- Rejected records: data/rejected/
- Curated outputs: data/curated/
- Reports: data/reports/

Curated sales facts will use Parquet partitioned
by order_month.

