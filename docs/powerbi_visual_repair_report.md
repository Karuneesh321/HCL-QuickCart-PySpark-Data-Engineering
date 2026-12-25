# Power BI Visual Repair Report

**Date:** 2026-12-25  
**Project:** `reports/powerbi/QuickCart_Executive_Dashboard.pbip`

## Repair

The `FactOrderLine` partition previously renamed the CSV fields and selected them without applying Power Query types. The CSV reader therefore supplied monetary fields as text while the model measures used `SUM` over those fields.

The partition now applies `Table.TransformColumnTypes` before selecting model columns. It converts `order_date` to `type date`, `quantity` to `Int64.Type`, and `unit_price`, `discount`, `gross_amount`, and `net_sales` to `type number` with the explicit `en-US` culture. The CSV values use a period as the decimal separator, so this locale parses the existing values without changing them.

The corresponding TMDL columns already use `dataType: double` for all four monetary fields. That matches Power Query `type number`; no presentation format is being used as a substitute for numeric conversion. Existing DAX `SUM` measures remain unchanged.

Invalid nonblank numeric text will raise a Power Query conversion error. It is not silently replaced with zero or text. Blank source values remain null. The inspected monetary values contain no blanks or invalid strings.

## Source value checks

The source file `reports/dashboard/order_line_fact.csv` has 99,200 data rows. Values were checked as decimal strings using `.` as the decimal separator.

| CSV column | Rows | Blank or null | Invalid nonblank numeric values | Model handling |
| --- | ---: | ---: | ---: | --- |
| `unit_price` | 99,200 | 0 | 0 | `type number`, `en-US`; TMDL `double` |
| `discount` | 99,200 | 0 | 0 | `type number`, `en-US`; TMDL `double` |
| `gross_amount` | 99,200 | 0 | 0 | `type number`, `en-US`; TMDL `double` |
| `net_sales` | 99,200 | 0 | 0 | `type number`, `en-US`; TMDL `double` |
| `list_price` | 99,200 | 0 | 0 | Source inspected; not selected into this model table |
| `successful_payment_amount` | 99,200 | 0 | 0 | Source inspected; not selected into this model table |
| `refunded_payment_amount` | 99,200 | 0 | 0 | Source inspected; not selected into this model table |

## Measure reconciliation

The values below were calculated from the CSV exports using the existing DAX measure formulas and compared with `reports/dashboard/dashboard_validation.csv` and the validated workbook summary in `reports/dashboard/excel_validation.json`. Monetary totals match the workbook values within one cent. The workbook validation reports source/CSV agreement and successful Excel reopening.

| Table | Measure | Formula result | Expected | Result |
| --- | --- | ---: | ---: | --- |
| FactOrderLine | Total Orders | 99,200 | 99,200 | PASS |
| FactOrderLine | Order Lines | 99,200 | 99,200 | PASS |
| FactOrderLine | Gross Sales | 3,661,254,564.76 | 3,661,254,564.76 | PASS |
| FactOrderLine | Discounts | 364,646,961.58 | 364,646,961.58 | PASS |
| FactOrderLine | Net Sales | 3,296,607,603.18 | 3,296,607,603.18 | PASS |
| FactOrderLine | Average Order Value | 33,231.9314836694 | 33,231.9314836694 | PASS |
| FactOrder | Orders | 99,200 | 99,200 | PASS |
| FactOrder | Orders Missing Payment | 5,052 | 5,052 | PASS |
| FactOrder | Orders Missing Delivery | 10,071 | 10,071 | PASS |
| FactOrder | Average Delivery Days | 3.9916708635 | 3.9916708635 | PASS |
| Reconciliation | Reconciliation Checks Passed | 9 | 9 | PASS |
| Reconciliation | Reconciliation Checks | 9 | 9 | PASS |

These are source-based formula reconciliations. They do not claim that Power BI Desktop has evaluated the measures after the TMDL edit.

## Power BI Desktop rendering status

**Not yet verified after the M change.** The live local Analysis Services endpoint is reachable. A DAX query against the currently loaded Desktop model still returns the reported error: `Calculation error in measure 'FactOrderLine'[Net Sales]: The function SUM cannot work with values of type String.` That model session was opened before this M edit, so it has not loaded the corrected partition. The native computer-use bridge reports that its native pipe is unavailable, so I could not reload the PBIP or inspect the Executive Overview, Sales Analysis, Product and Customer Analysis, or Payment and Delivery pages. The report design and visual definitions were not changed. Actual in-model row counts and live visual rendering remain to be confirmed after reopening the PBIP with the saved M change.

No Excel workbook or raw dataset was modified. No commit or push was made.
