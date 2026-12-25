# QuickCart Executive Dashboard Power BI Project

Open `QuickCart_Executive_Dashboard.pbip` in Power BI Desktop. This PBIP project uses the existing full-refresh extracts in `reports/dashboard/` and contains five pages: Executive Overview, Sales Analysis, Product and Customer Analysis, Payment and Delivery, and Data Quality.

## Model

- `FactOrderLine` is the sales fact at one row per `order_line_id`.
- `FactOrder` is one row per `order_id`, used for payment status, delivery status, missing-record flags and duration.
- `DimProduct`, `DimCustomer`, and `DimDate` filter the facts. `DimDate` is generated from the observed order-date range.
- `Reconciliation` loads the nine validated dashboard checks.
- The active one-to-many relationships are in `QuickCart_Executive_Dashboard.SemanticModel/definition/relationships.tmdl`.

No payment amount is present in the sales fact. Payment or delivery values are not summed at order-line grain.

## Measures

The project defines 12 DAX measures for sales totals, distinct orders, line counts, average order value, order-grain missing payment/delivery counts, average delivery days, and passed/total reconciliation checks. `measure_validation.csv` independently recalculates these measures from the existing CSV extracts; it is not a Power BI engine execution log.

## Data path and refresh

Power Query currently points to this workspace's absolute `reports/dashboard` directory. If the repository is moved, update the `File.Contents("...")` path in the `FactOrderLine.tmdl`, `FactOrder.tmdl`, and `Reconciliation.tmdl` partitions, then refresh in Power BI Desktop.

The report uses the full-refresh `integrated_sales` exports. The cumulative incremental snapshot is excluded to avoid mixing full-refresh and cumulative data.

## Validation and remaining Desktop check

The project JSON files validate against the Microsoft PBIR/PBIP schemas. All report field references resolve to model columns/measures, the model manifest contains six tables and five relationships, and all 12 DAX measures independently reconcile to source values.

The installed Power BI Desktop could not be operated through this session because the native computer-use bridge was unavailable. Open the PBIP locally, refresh the three CSV-backed queries if prompted, and confirm all five pages render before saving. No PBIX is included.
