# QuickCart - Dataset Generation

## Contributor

- Name: Deekshith R
- Role: Acting Team Leader and Lead PySpark ETL Engineer
- Hackathon: Day 05
- Date: 25 December 2026

## Objective

Generate realistic e-commerce datasets for large-scale
PySpark ingestion, cleansing, integration, analytics,
performance investigation and incremental processing.

## Generation Method

- Python-based synthetic data generation
- Faker library for customer names
- Fixed random seed: 42
- Website and mobile sales channels
- Eight Indian cities
- Seven product categories
- Intentional data-quality and reconciliation scenarios

## Base Dataset Targets

| Dataset | Expected records |
|---|---:|
| Customers | 10020 |
| Products | 1010 |
| Orders | 100200 |
| Payments | 95200 |
| Deliveries | 90000 |
| Total | 296430 |

## Incremental Batch Targets

| Dataset | Expected records |
|---|---:|
| Orders | 5000 |
| Payments | 4750 |
| Deliveries | 4500 |
| Total | 14250 |

## Injected Scenarios

| Scenario | Count |
|---|---:|
| Missing customer ID | 100 |
| Unmatched customer ID | 100 |
| Unmatched product ID | 100 |
| Invalid quantity | 100 |
| Invalid unit price | 100 |
| Invalid discount | 100 |
| Malformed order date | 100 |
| Invalid channel | 100 |
| Duplicate order line | 200 |
| Duplicate customer | 20 |
| Duplicate product | 10 |
| Unmatched payment | 100 |
| Additional payment attempts | 200 |
| Unmatched delivery | 100 |
| Invalid delivery chronology | 50 |
| Total scenario injections | 1480 |

## Business Design

- order_line_id identifies individual order lines.
- order_id links orders with payments and deliveries.
- Multiple payment attempts support join multiplication tests.
- Missing and unmatched records support reconciliation.
- Bengaluru-heavy order distribution supports skew analysis.
- The second batch supports incremental processing tests.

## Limitations

The datasets are synthetic and do not represent actual
customer transactions.

The base generator creates one line per order. Additional
multi-line test fixtures are required to validate order-level
aggregation independently.

Scenario injection counts are not necessarily unique
invalid-record counts. Multiple payment attempts are
not automatically treated as invalid.

The incremental batch contains new records and does not
yet demonstrate updates to existing records.

## Reproduction

Run:

    python src/generate_datasets.py

## Execution Evidence

- [Dataset Generation](screenshots/Deekshith/04_Dataset_Generation.png)
- [Raw Dataset Counts](screenshots/Deekshith/05_Raw_Dataset_Counts.png)
- [Incremental Dataset Counts](screenshots/Deekshith/06_Incremental_Dataset_Counts.png)
- [Injected Scenarios](screenshots/Deekshith/07_Injected_Data_Quality_Issues.png)
- [Dataset Validation](screenshots/Deekshith/08_Dataset_Validation.png)

## Execution Reports

- [Generation Log](../logs/dataset_generation.log)
- [Validation Log](../logs/dataset_validation.log)
- [Scenario Report](../data/reports/dataset_generation_report.csv)

