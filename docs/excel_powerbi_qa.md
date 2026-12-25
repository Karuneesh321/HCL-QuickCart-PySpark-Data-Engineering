# Excel and Power BI Deliverables QA

## Deliverables

- `reports/dashboard/QuickCart_Executive_Report.xlsx`: eight worksheets, filterable source and analysis tables, formula-backed KPI cards and reconciliation checks, and seven native Excel charts.
- `reports/powerbi/QuickCart_Executive_Dashboard.pbip`: PBIP project with TMDL semantic model, five PBIR report pages and 23 visuals.
- `reports/powerbi/measure_validation.csv`: independent source-based checks for every DAX measure.
- `scripts/build_excel_report.ps1` and `scripts/validate_excel_report.ps1`: workbook build and reopen validation.
- `scripts/build_powerbi_project.py` and `scripts/validate_powerbi_project.py`: project build and structural/schema validation.

## Results

Excel was reopened in Microsoft Excel. All eight sheets and seven charts were present. Chart series formulas pointed to the intended monthly/daily, product/category, customer, payment-status and delivery-status tables. All nine workbook checks passed. Excel formulas returned 99,200 orders and lines, $3,661,254,564.76 gross, $364,646,961.58 discounts and $3,296,607,603.18 net sales. The source table's first order-line key was checked against the CSV export.

The raw Excel sums contain floating-point fractions of a cent (maximum displayed difference below $0.01); the workbook reconciliation formulas round currency comparisons to cents. Source report values are preserved at their documented precision.

Power BI validation passed for 34 JSON documents against the Microsoft PBIP/PBIR schemas. Five pages, 23 visuals, six semantic model tables, five relationships and 12 measures were found. All visual model references resolve. All 12 DAX definitions independently reconcile against the existing CSV data. This validates the project definition and metric logic; it does not execute DAX inside the Power BI engine.

## Grain and scope checks

Sales KPIs sum `FactOrderLine` at order-line grain. Payment and delivery status/duration measures count or average `FactOrder` at order grain. Payment amounts are omitted from sales aggregation. The full-refresh snapshot is used; the cumulative incremental snapshot is not appended or combined.

The Excel unmatched payment and delivery check rows use the already validated dashboard source report values because the dashboard CSV export contains the reconciliation checks, not unmatched-record detail rows. These values are 853 and 821. The Power BI Reconciliation table applies the same existing validation CSV.

## Existing Spark test

The repository environment guide specifies PySpark 3.5.3 and this machine has Java 17. PySpark 3.5.3 and its Py4J dependency were installed in the active Python 3.12 environment. `test_spark.py` starts Spark successfully, but the local Python worker exits before returning the three-row DataFrame (`Python worker exited unexpectedly`, followed by EOF). Setting `PYSPARK_PYTHON`, `PYSPARK_DRIVER_PYTHON`, `SPARK_LOCAL_IP`, and Python fault-handler settings did not resolve it. The PySpark smoke test is therefore **failed** in this Windows environment; it is not represented as a pass. Spark also reports the expected missing `winutils.exe` warning. No ETL source or test code was changed.

## Remaining Power BI action

Open the PBIP file in Power BI Desktop and refresh the CSV-backed queries. If the project is moved from this checkout, replace the absolute `File.Contents` paths in the three source-backed TMDL tables. The native computer-use bridge was unavailable during this session, so an in-Desktop visual render check could not be performed. No PBIX is claimed or included.
