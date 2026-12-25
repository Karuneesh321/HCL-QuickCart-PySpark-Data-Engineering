# HCL QuickCart – PySpark Data Engineering & Business Analytics Platform

<p align="center">
  <strong>End-to-End Data Engineering | Distributed Processing | Data Quality | Business Intelligence</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?logo=python" />
  <img src="https://img.shields.io/badge/Apache%20Spark-PySpark-orange?logo=apachespark" />
  <img src="https://img.shields.io/badge/Power%20BI-Analytics-yellow?logo=powerbi" />
  <img src="https://img.shields.io/badge/Streamlit-Dashboard-red?logo=streamlit" />
  <img src="https://img.shields.io/badge/GitHub-Version%20Control-black?logo=github" />
</p>

## 1. Project Overview

**HCL QuickCart** is an end-to-end data engineering and business analytics solution developed as part of the HCL Data Engineering Hackathon.

The project demonstrates how multiple e-commerce datasets can be ingested, cleaned, transformed, integrated, validated and converted into business-ready analytical datasets using Python and Apache PySpark.

The platform follows a modular ETL architecture and supports scalable data processing, data-quality monitoring, incremental processing, analytical transformations and executive reporting.

The final solution provides business insights through:

- Interactive Streamlit dashboards.
- An Excel executive reporting workbook.
- A Power BI executive analytics project.
- Automated data-quality and reconciliation reports.

### Project Objectives

1. Build a scalable PySpark-based ETL pipeline.
2. Integrate multiple e-commerce datasets.
3. Implement automated data cleansing and validation.
4. Support full-refresh and incremental data processing.
5. Store processed data in an organized Parquet-based structure.
6. Perform advanced business analytics using Spark SQL and PySpark.
7. Build executive dashboards using Power BI, Excel and Streamlit.
8. Maintain reproducible workflows using Git and GitHub.

---

## 2. System Architecture

The project follows a layered data engineering architecture:

```text
                 HCL QUICKCART
        END-TO-END DATA ENGINEERING PLATFORM

                    DATA SOURCES
                         |
       Customers | Products | Orders
          Payments | Deliveries
                         |
                         v
                 DATA INGESTION
              Python + Apache PySpark
                         |
                         v
                 DATA CLEANSING
       Null Handling | Duplicates | Validation
                         |
                         v
               DATA TRANSFORMATION
          Standardization | Joins | Enrichment
                         |
                         v
                DATA INTEGRATION
       Customer + Product + Order + Payment
                  + Delivery
                         |
                         v
                DATA VALIDATION
        Schema | Business Rules | Reconciliation
                         |
                         v
                 DATA STORAGE
             Parquet / Partitioned Data
                         |
                         v
               BUSINESS ANALYTICS
           Spark SQL | Window Functions
                         |
                         v
               ANALYTICAL DATA MODEL
              Fact and Dimension Tables
                         |
                         v
               BUSINESS INTELLIGENCE
             /          |          \
            /           |           \
       Power BI       Excel       Streamlit
            \           |           /
             \          |          /
                  EXECUTIVE REPORTING
```

### Architecture Layers

| Layer | Responsibility |
|---|---|
| Data Sources | E-commerce customers, products, orders, payments and deliveries |
| Ingestion | Reading source files and profiling datasets |
| Cleansing | Removing invalid records, duplicates and handling missing values |
| Transformation | Standardizing, enriching and transforming records |
| Integration | Combining business datasets at the correct grain |
| Validation | Schema checks, business rules and reconciliation |
| Storage | Organized Parquet datasets and reporting extracts |
| Analytics | Aggregations, trends, rankings and window functions |
| BI | Interactive dashboards and executive reporting |

---

## 3. Technology Stack

| Technology | Usage |
|---|---|
| Python | ETL development and automation |
| Apache PySpark | Distributed data processing |
| Spark SQL | Analytical queries and aggregations |
| Pandas | Reporting extracts and supporting data operations |
| Parquet | Structured analytical data storage |
| Streamlit | Interactive web dashboard |
| Plotly | Interactive charts and visualizations |
| Microsoft Power BI | Executive analytics and semantic modelling |
| DAX | Business intelligence measures |
| Microsoft Excel | Executive reports, KPIs and charts |
| Git | Version control |
| GitHub | Collaboration, branches and pull requests |
| VS Code | Development environment |

---

## 4. Repository Structure

```text
HCL-QuickCart-PySpark-Data-Engineering/
│
├── config/
│   └── pipeline_config.json
│
├── data/
│   ├── raw/
│   ├── incremental/
│   ├── cleaned/
│   ├── processed/
│   ├── curated/
│   ├── rejected/
│   └── reports/
│
├── src/
│   ├── ingestion.py
│   ├── cleansing.py
│   ├── integration.py
│   ├── incremental_processing.py
│   ├── parquet_storage.py
│   ├── business_analytics.py
│   ├── advanced_transformations.py
│   ├── window_functions.py
│   ├── spark_utils.py
│   ├── schemas.py
│   ├── validate_integrated_data.py
│   ├── spark_sql_checks.py
│   ├── run_pipeline.py
│   ├── run_m4_analytics.py
│   └── run_m5_window_functions.py
│
├── dashboard/
│   └── app.py
│
├── reports/
│   ├── dashboard/
│   │   └── QuickCart_Executive_Report.xlsx
│   │
│   └── powerbi/
│       ├── QuickCart_Executive_Dashboard.pbip
│       ├── QuickCart_Executive_Dashboard.Report/
│       └── QuickCart_Executive_Dashboard.SemanticModel/
│
├── docs/
│   ├── data_dictionary.md
│   ├── data_integration.md
│   ├── dashboard_documentation.md
│   ├── business_metrics_validation.md
│   ├── excel_powerbi_qa.md
│   └── screenshots/
│
├── logs/
│
├── test_spark.py
├── requirements.txt
├── README.md
└── .gitignore
```

*Note: The structure above describes the principal project components. Some supporting files and directories may vary between branches.*

---

## 5. Development Environment Setup

### Prerequisites

Install the following:

- Python 3.x
- Java Development Kit compatible with the installed PySpark version
- Apache PySpark
- Git
- Visual Studio Code
- Microsoft Excel
- Power BI Desktop (for the Power BI project)

### Clone the Repository

```bash
git clone https://github.com/Karuneesh321/HCL-QuickCart-PySpark-Data-Engineering.git

cd HCL-QuickCart-PySpark-Data-Engineering
```

### Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use:

```powershell
.venv\Scripts\activate.bat
```

### Install Dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

Install dashboard dependencies if maintained separately:

```bash
pip install streamlit plotly pandas
```

### Verify Installations

```bash
python --version

python -c "import pyspark; print(pyspark.__version__)"

git --version
```

**Environment note:** PySpark execution on Windows may require a compatible Java installation and correctly configured Python worker environment. Refer to the project logs and troubleshooting documentation if Spark workers fail.

---

## 6. ETL Pipeline Workflow

The ETL pipeline is organized into modular stages.

### Stage 1 – Data Ingestion

- Read source datasets.
- Inspect schemas and column types.
- Profile source data.
- Generate ingestion summaries.

### Stage 2 – Data Cleansing

- Handle missing values.
- Remove duplicate records.
- Validate business keys.
- Identify invalid records.
- Store rejected records separately.
- Generate cleansing reports.

### Stage 3 – Data Integration

Integrate the cleaned datasets using appropriate business keys.

The integration layer combines:

- Customers
- Products
- Orders
- Payments
- Deliveries

Payment and delivery information is aggregated at order level before joining to the order-line fact dataset to prevent unintended row multiplication.

### Stage 4 – Incremental Processing

The incremental processing module supports:

- Incremental source batches.
- Checkpoint management.
- Watermark tracking.
- Duplicate prevention.
- Existing-record detection.
- Reconciliation of incremental processing results.

Full-refresh outputs and cumulative incremental snapshots are maintained separately.

### Stage 5 – Parquet Storage

Processed analytical data is stored in Parquet format.

Benefits include:

- Efficient analytical reads.
- Columnar storage.
- Compression.
- Structured partitioning.
- Reusable analytical datasets.

### Stage 6 – Business Analytics

Advanced analytical transformations include:

- Daily and monthly sales analysis.
- Category-level revenue.
- Channel-level revenue.
- Top products.
- Top customers.
- Running revenue calculations.
- Customer order rankings.
- Payment and delivery status analysis.

---

## 7. Data Quality and Validation

Data quality is integrated throughout the ETL process.

Validation includes:

- Schema validation.
- Null-value checks.
- Duplicate detection.
- Primary-key uniqueness.
- Referential integrity.
- Business-rule validation.
- Order amount reconciliation.
- Payment and delivery matching.
- Source-to-target record reconciliation.

Invalid records are separated into rejection outputs for investigation.

### Latest Validated Full-Refresh Results

| Metric | Validated Result |
|---|---:|
| Integrated order lines | 99,200 |
| Unique order lines | 99,200 |
| Gross sales | 3,661,254,564.76 |
| Discounts | 364,646,961.58 |
| Net sales | 3,296,607,603.18 |
| Orders missing payments | 5,052 |
| Orders missing deliveries | 10,071 |
| Unmatched payment records | 853 |
| Unmatched delivery records | 821 |

These are source-data monetary values. Confirm the dataset's currency metadata before assigning a currency symbol in external presentations.

### Integration Reconciliation

The full-refresh integration validation confirmed:

- Order-line count preservation.
- Unique order-line preservation.
- Gross sales preservation.
- Discount preservation.
- Net sales preservation.
- Master-reference validation.

**Integration validation: 6/6 checks passed.**

---

## 8. Executive Dashboard and Reporting

### A. Streamlit Dashboard

The Streamlit dashboard provides interactive business analytics.

Features include:

- Sales KPIs.
- Order and order-line analysis.
- Revenue trends.
- Product category analysis.
- Sales channel analysis.
- Top products and customers.
- Payment status.
- Delivery performance.
- Missing-record monitoring.
- Data-quality indicators.

Run the dashboard:

```bash
streamlit run dashboard/app.py
```

### B. Excel Executive Report

File:

```text
reports/dashboard/QuickCart_Executive_Report.xlsx
```

The workbook contains eight worksheets and seven charts, with KPI formulas, filterable tables and source data.

Excel validation:

**9/9 reconciliation checks passed.**

### C. Power BI Executive Dashboard

Project:

```text
reports/powerbi/QuickCart_Executive_Dashboard.pbip
```

The Power BI project contains:

- Five report pages.
- Six semantic-model tables.
- Five relationships.
- Twelve DAX measures.
- Executive reporting and analytical views.
- Power BI-ready CSV-backed datasets.

The reported independent measure validation passed:

**12/12 checks passed.**

Power BI Desktop rendering and refresh should be verified in the local Power BI environment before claiming final visual sign-off.

---

## 9. Testing and Validation

The project includes automated testing and reporting evidence.

Validation activities cover:

- Pipeline stage execution.
- Data transformation.
- Integration reconciliation.
- Parquet storage and readback.
- Incremental processing.
- Dashboard metric validation.
- Excel report validation.
- Power BI measure validation.

### Dashboard Validation Summary

| Test | Result |
|---|---|
| Dashboard reconciliations | 9/9 passed |
| Streamlit application test | Passed |
| Streamlit metrics and chart checks | 12 metrics and 9 charts |
| Excel reconciliation | 9/9 passed |
| Power BI measure validation | 12/12 passed |
| Python compilation | Passed |
| HTTP launch check | Passed |
| PySpark Windows smoke test | Environment issue documented |

Refer to `docs/` and `data/reports/` for detailed validation evidence.

---

## 10. Git and GitHub Workflow

The project uses feature-based development and pull requests.

### Clone and Configure

```bash
git clone https://github.com/Karuneesh321/HCL-QuickCart-PySpark-Data-Engineering.git

cd HCL-QuickCart-PySpark-Data-Engineering
```

### Create a Feature Branch

```bash
git checkout main

git pull origin main

git checkout -b feature/your-task-name
```

### Check Changes

```bash
git status

git diff
```

### Commit Changes

```bash
git add .

git commit -m "Complete QuickCart project contribution"
```

### Push Branch

```bash
git push -u origin feature/your-task-name
```

### Pull Request Workflow

1. Push your feature branch.
2. Open GitHub.
3. Create a pull request targeting `main`.
4. Add a meaningful description.
5. Request review from teammates.
6. Resolve requested changes.
7. Merge after approval and successful checks.

Do not directly overwrite shared branches or force-push collaborative work.

---

## 11. Team Collaboration

The project was developed collaboratively using role-based responsibilities.

Key contribution areas include:

- PySpark ETL development.
- Advanced Spark analytics.
- Performance engineering.
- Data validation and QA.
- Executive dashboard development.
- Excel and Power BI reporting.
- Documentation and GitHub integration.

Team contributions were coordinated through Git branches, commits and pull requests.

---

## 12. Project Deliverables

| Deliverable | Location |
|---|---|
| ETL source code | `src/` |
| Pipeline configuration | `config/` |
| Raw and processed datasets | `data/` |
| Validation reports | `data/reports/` |
| Streamlit dashboard | `dashboard/app.py` |
| Excel executive report | `reports/dashboard/` |
| Power BI project | `reports/powerbi/` |
| Project documentation | `docs/` |
| Execution logs | `logs/` |

---

## 13. Future Enhancements

Potential improvements include:

1. Deploying the pipeline to a cloud-based data platform.
2. Automating scheduled incremental ingestion.
3. Implementing orchestration using Apache Airflow.
4. Integrating cloud data lakes and warehouses.
5. Publishing Power BI dashboards to a workspace.
6. Adding role-based dashboard access.
7. Implementing automated monitoring and alerting.
8. Improving Spark performance through partition and resource tuning.

---

## 14. Conclusion

HCL QuickCart demonstrates a complete data engineering and analytics workflow, from source data ingestion to executive-level business reporting.

The project combines Python, Apache PySpark, structured data storage, analytical transformations, data-quality validation and business intelligence tools into a modular and collaborative solution.

It highlights practical experience in:

- Building ETL pipelines.
- Working with distributed data processing.
- Integrating heterogeneous datasets.
- Implementing data-quality controls.
- Performing business analytics.
- Developing interactive dashboards.
- Managing collaborative software development through GitHub.

---

## Repository

**GitHub:**  
https://github.com/Karuneesh321/HCL-QuickCart-PySpark-Data-Engineering

**Dashboard branch:**  
`feature/dashboard-reporting`

**Latest dashboard delivery commit:**  
`8b30580`

**Project:** HCL QuickCart – PySpark Data Engineering & Business Analytics Platform
