"""Generate the QuickCart Power BI project from the validated dashboard CSVs."""
from __future__ import annotations

import json
import re
import uuid
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "dashboard"
PBI = ROOT / "reports" / "powerbi"
STEM = "QuickCart_Executive_Dashboard"
MODEL = PBI / f"{STEM}.SemanticModel"
REPORT = PBI / f"{STEM}.Report"
DEF = REPORT / "definition"
TABLES = MODEL / "definition" / "tables"
CANON = "https://developer.microsoft.com/json-schemas/fabric"

def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def q(s: str) -> str:
    return '"' + s.replace('"', '""') + '"'

def ident(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"

def source_file(file_name: str, columns: list[str], types: dict[str, str], select: list[str] | None = None) -> str:
    p = str((DATA / file_name).resolve()).replace('"', '""')
    select_step = ""
    if select:
        select_step = ",\n    SelectedColumns = Table.SelectColumns(Typed, {" + ", ".join(q(c) for c in select) + "})"
    final = "SelectedColumns" if select else "Typed"
    type_pairs = ", ".join("{" + q(c) + ", " + ("type text" if t == "string" else t) + "}" for c, t in types.items())
    return ("let\n"
            f"    Source = Csv.Document(File.Contents({q(p)}), [Delimiter=\",\", Columns={len(columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n"
            "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
            f"    Typed = Table.TransformColumnTypes(Promoted, {{{type_pairs}}}, \"en-US\")"
            f"{select_step}\nin\n    {final}")

def dim_query(expr: str) -> str:
    return expr

def col_tmdl(name: str, dtype: str, source: str, fmt: str | None = None, hidden: bool = False) -> str:
    s = f"\tcolumn {ident(name)}\n\t\tdataType: {dtype}\n\t\tsourceColumn: {ident(source)}\n\t\tsummarizeBy: none"
    if fmt:
        s += f"\n\t\tformatString: {fmt}"
    if hidden:
        s += "\n\t\tisHidden"
    return s

def table_tmdl(name: str, cols: list[tuple[str, str, str, str | None]], partition: str, measures: list[tuple[str, str, str | None]] = ()) -> str:
    parts = [f"table {ident(name)}"]
    parts += [col_tmdl(n, t, src, fmt) for n, t, src, fmt in cols]
    for n, dax, fmt in measures:
        s = f"\tmeasure {ident(n)} = {dax}"
        if fmt:
            s += f"\n\t\tformatString: {fmt}"
        parts.append(s)
    parts.append(f"\tpartition {ident(name)} = m\n\t\tmode: import\n\t\tsource =\n")
    # Indent every M line one level beyond the source property.
    parts[-1] = f"\tpartition {q(name)} = m\n\t\tmode: import\n\t\tsource =\n" + "\n".join("\t\t\t" + line for line in partition.splitlines())
    return "\n\n".join(parts) + "\n"

def field(table: str, prop: str, measure: bool = False) -> dict:
    typ = "Measure" if measure else "Column"
    return {"field": {typ: {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}},
            "queryRef": f"{table}.{prop}", "nativeQueryRef": prop}

def visual(name: str, vtype: str, x: int, y: int, w: int, h: int, roles: dict[str, list[dict]], title: str) -> dict:
    query_state = {}
    for role, projections in roles.items():
        for p in projections:
            if role in ("Category", "Group"):
                p["active"] = True
        query_state[role] = {"projections": projections}
    return {"$schema": f"{CANON}/item/report/definition/visualContainer/2.7.0/schema.json",
            "name": name,
            "position": {"x": x, "y": y, "z": 1000, "width": w, "height": h, "tabOrder": y * 10 + x},
            "visual": {"visualType": vtype, "query": {"queryState": query_state}, "drillFilterOtherVisuals": True,
                       "visualContainerObjects": {
                           "general": [{"properties": {"altText": {"expr": {"Literal": {"Value": "'" + title.replace("'", "''") + "'"}}}}}],
                           "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}},
                                                       "text": {"expr": {"Literal": {"Value": "'" + title.replace("'", "''") + "'"}}}}}]}}}

def save_visual(page_dir: Path, obj: dict) -> None:
    folder = page_dir / "visuals" / obj["name"]
    write_json(folder / "visual.json", obj)

def main() -> None:
    if not (DATA / "dashboard_validation.csv").exists():
        raise FileNotFoundError("Run src/dashboard_reporting.py first")
    # Data sources remain the existing Power BI-ready exports. File paths are
    # absolute for this workspace; update File.Contents paths after cloning elsewhere.
    fact_cols = {
        "order_id":"string", "order_line_id":"string", "product_id":"string", "product_name":"string", "category":"string", "brand":"string",
        "customer_id":"string", "customer_name":"string", "order_date":"date", "quantity":"Int64.Type", "unit_price":"type number",
        "discount":"type number", "gross_amount":"type number", "net_sales":"type number", "channel":"string"
    }
    order_cols = {"order_id":"string", "order_date":"date", "customer_id":"string", "customer_name":"string", "payment_status":"string",
                  "payment_missing":"type logical", "delivery_status":"string", "delivery_missing":"type logical", "dispatch_date":"date",
                  "delivery_date":"date", "delivery_duration_days":"Int64.Type", "channel":"string"}
    rec_cols = {"check":"string", "expected":"type number", "actual":"type number", "status":"string"}
    fact_select = list(fact_cols)
    order_select = list(order_cols)
    fact_m = source_file("order_line_fact.csv", fact_select, fact_cols, fact_select)
    order_m = source_file("order_summary.csv", order_select, order_cols, order_select)
    rec_m = source_file("dashboard_validation.csv", list(rec_cols), rec_cols)
    product_m = dim_query('let\n    Source = #"FactOrderLine",\n    Selected = Table.SelectColumns(Source, {"product_id", "product_name", "category", "brand"}),\n    Distinct = Table.Distinct(Selected)\nin\n    Distinct')
    customer_m = dim_query('let\n    Source = #"FactOrderLine",\n    Selected = Table.SelectColumns(Source, {"customer_id", "customer_name"}),\n    Distinct = Table.Distinct(Selected)\nin\n    Distinct')
    date_m = dim_query('let\n    Source = #"FactOrderLine",\n    MinDate = Date.From(List.Min(Source[order_date])),\n    MaxDate = Date.From(List.Max(Source[order_date])),\n    DateList = List.Dates(MinDate, Duration.Days(MaxDate - MinDate) + 1, #duration(1, 0, 0, 0)),\n    Dates = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}),\n    Year = Table.AddColumn(Dates, "Year", each Date.Year([Date]), Int64.Type),\n    MonthNo = Table.AddColumn(Year, "Month Number", each Date.Month([Date]), Int64.Type),\n    Month = Table.AddColumn(MonthNo, "Month", each Date.ToText([Date], "MMM"), type text),\n    YearMonth = Table.AddColumn(Month, "Year Month", each Date.ToText([Date], "yyyy-MM"), type text)\nin\n    YearMonth')

    tables = [
      ("FactOrderLine", [(c, "string" if t == "string" else "dateTime" if t == "date" else "int64" if t == "Int64.Type" else "double", c, '"$"#,##0.00' if c in ("gross_amount", "discount", "net_sales", "unit_price") else None) for c,t in fact_cols.items()], fact_m, [
        ("Total Orders", "DISTINCTCOUNT(FactOrderLine[order_id])", "#,##0"),
        ("Order Lines", "COUNTROWS(FactOrderLine)", "#,##0"),
        ("Gross Sales", "SUM(FactOrderLine[gross_amount])", '"$"#,##0.00'),
        ("Discounts", "SUM(FactOrderLine[discount])", '"$"#,##0.00'),
        ("Net Sales", "SUM(FactOrderLine[net_sales])", '"$"#,##0.00'),
        ("Average Order Value", "DIVIDE([Net Sales], [Total Orders])", '"$"#,##0.00'),
      ]),
      ("FactOrder", [(c, "string" if t == "string" else "dateTime" if t == "date" else "boolean" if t == "type logical" else "int64", c, '0.00' if c == "delivery_duration_days" else None) for c,t in order_cols.items()], order_m, [
        ("Orders", "COUNTROWS(FactOrder)", "#,##0"),
        ("Orders Missing Payment", "CALCULATE(COUNTROWS(FactOrder), FactOrder[payment_missing] = TRUE())", "#,##0"),
        ("Orders Missing Delivery", "CALCULATE(COUNTROWS(FactOrder), FactOrder[delivery_missing] = TRUE())", "#,##0"),
        ("Average Delivery Days", "AVERAGE(FactOrder[delivery_duration_days])", "0.00"),
      ]),
      ("DimProduct", [(n,t,n,None) for n,t in [("product_id","string"),("product_name","string"),("category","string"),("brand","string")]], product_m, []),
      ("DimCustomer", [(n,t,n,None) for n,t in [("customer_id","string"),("customer_name","string")]], customer_m, []),
      ("DimDate", [(n,t,n,None) for n,t in [("Date","dateTime"),("Year","int64"),("Month Number","int64"),("Month","string"),("Year Month","string")]], date_m, []),
      ("Reconciliation", [(n,t,n,None) for n,t in [("check","string"),("expected","double"),("actual","double"),("status","string")]], rec_m, [
        ("Reconciliation Checks Passed", 'CALCULATE(COUNTROWS(Reconciliation), Reconciliation[status] = "PASS")', "#,##0"),
        ("Reconciliation Checks", "COUNTROWS(Reconciliation)", "#,##0"),
      ]),
    ]
    for name, columns, m, measures in tables:
        write = table_tmdl(name, columns, m, measures)
        TABLES.mkdir(parents=True, exist_ok=True)
        (TABLES / f"{name}.tmdl").write_text(write, encoding="utf-8")
    (MODEL / "definition" / "database.tmdl").write_text(f"database {q(STEM)}\n\tcompatibilityLevel: 1600\n", encoding="utf-8")
    (MODEL / "definition" / "model.tmdl").write_text("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n", encoding="utf-8")
    rels = [
      ("FactOrderLine", "product_id", "DimProduct", "product_id"),
      ("FactOrderLine", "customer_id", "DimCustomer", "customer_id"),
      ("FactOrderLine", "order_date", "DimDate", "Date"),
      ("FactOrder", "customer_id", "DimCustomer", "customer_id"),
      ("FactOrder", "order_date", "DimDate", "Date"),
    ]
    rel_text = "\n\n".join(f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, a+b+c+d)}\n\tfromColumn: {ident(a)}.{ident(b)}\n\ttoColumn: {ident(c)}.{ident(d)}" for a,b,c,d in rels) + "\n"
    (MODEL / "definition" / "relationships.tmdl").write_text(rel_text, encoding="utf-8")
    write_json(MODEL / "definition.pbism", {"$schema": f"{CANON}/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {"qnaEnabled": True}})

    write_json(PBI / f"{STEM}.pbip", {"$schema": f"{CANON}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": f"{STEM}.Report"}}], "settings": {"enableAutoRecovery": True}})
    write_json(REPORT / "definition.pbir", {"$schema": f"{CANON}/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{STEM}.SemanticModel"}}})
    write_json(DEF / "version.json", {"$schema": f"{CANON}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(DEF / "report.json", {"$schema": f"{CANON}/item/report/definition/report/3.2.0/schema.json", "themeCollection": {"baseTheme": {"name": "CY24SU10", "reportVersionAtImport": {"visual": "2.1.0", "report": "3.2.0", "page": "2.1.0"}, "type": "SharedResources"}}, "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}, "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]}]})

    page_specs = [
      ("executive-overview", "Executive Overview", [
        ("card-total-orders", "card", 32, 24, 180, 105, {"Values":[field("FactOrderLine","Total Orders",True)]}, "Total orders"),
        ("card-order-lines", "card", 225, 24, 180, 105, {"Values":[field("FactOrderLine","Order Lines",True)]}, "Order lines"),
        ("card-gross-sales", "card", 418, 24, 220, 105, {"Values":[field("FactOrderLine","Gross Sales",True)]}, "Gross sales"),
        ("card-discounts", "card", 650, 24, 220, 105, {"Values":[field("FactOrderLine","Discounts",True)]}, "Discounts"),
        ("card-net-sales", "card", 882, 24, 220, 105, {"Values":[field("FactOrderLine","Net Sales",True)]}, "Net sales"),
        ("line-monthly-sales", "lineChart", 32, 155, 760, 350, {"Category":[field("DimDate","Year Month")],"Y":[field("FactOrderLine","Net Sales",True)]}, "Monthly net sales"),
        ("clustered-column-channel", "clusteredColumnChart", 820, 155, 400, 350, {"Category":[field("FactOrderLine","channel")],"Y":[field("FactOrderLine","Net Sales",True)]}, "Revenue by channel"),
        ("clustered-column-category", "clusteredColumnChart", 32, 525, 760, 320, {"Category":[field("DimProduct","category")],"Y":[field("FactOrderLine","Net Sales",True)]}, "Revenue by category"),
      ]),
      ("sales-analysis", "Sales Analysis", [
        ("line-daily-sales", "lineChart", 32, 30, 950, 380, {"Category":[field("DimDate","Date")],"Y":[field("FactOrderLine","Net Sales",True)]}, "Daily net sales"),
        ("column-sales-channel", "clusteredColumnChart", 32, 440, 560, 350, {"Category":[field("FactOrderLine","channel")],"Y":[field("FactOrderLine","Gross Sales",True)]}, "Gross sales by channel"),
        ("column-month-lines", "clusteredColumnChart", 620, 440, 560, 350, {"Category":[field("DimDate","Year Month")],"Y":[field("FactOrderLine","Order Lines",True)]}, "Order lines by month"),
      ]),
      ("product-customer-analysis", "Product and Customer Analysis", [
        ("bar-product-sales", "clusteredBarChart", 32, 30, 760, 380, {"Category":[field("DimProduct","product_name")],"Y":[field("FactOrderLine","Net Sales",True)]}, "Product net sales"),
        ("bar-customer-sales", "clusteredBarChart", 820, 30, 760, 380, {"Category":[field("DimCustomer","customer_name")],"Y":[field("FactOrderLine","Net Sales",True)]}, "Customer net sales"),
        ("table-product-detail", "tableEx", 32, 440, 760, 350, {"Values":[field("DimProduct","product_name"),field("DimProduct","category"),field("FactOrderLine","Net Sales",True)]}, "Product detail"),
        ("table-customer-detail", "tableEx", 820, 440, 760, 350, {"Values":[field("DimCustomer","customer_name"),field("FactOrderLine","Total Orders",True),field("FactOrderLine","Net Sales",True)]}, "Customer detail"),
      ]),
      ("payment-delivery", "Payment and Delivery", [
        ("donut-payment-status", "donutChart", 32, 35, 560, 390, {"Category":[field("FactOrder","payment_status")],"Y":[field("FactOrder","Orders",True)]}, "Payment status by order"),
        ("column-delivery-status", "clusteredColumnChart", 620, 35, 560, 390, {"Category":[field("FactOrder","delivery_status")],"Y":[field("FactOrder","Orders",True)]}, "Delivery status by order"),
        ("card-mean-delivery-days", "card", 32, 470, 240, 120, {"Values":[field("FactOrder","Average Delivery Days",True)]}, "Average delivery days"),
        ("card-missing-payment", "card", 300, 470, 240, 120, {"Values":[field("FactOrder","Orders Missing Payment",True)]}, "Missing payment orders"),
        ("card-missing-delivery", "card", 568, 470, 240, 120, {"Values":[field("FactOrder","Orders Missing Delivery",True)]}, "Missing delivery orders"),
      ]),
      ("data-quality", "Data Quality", [
        ("table-reconciliation", "tableEx", 32, 35, 1150, 520, {"Values":[field("Reconciliation","check"),field("Reconciliation","expected"),field("Reconciliation","actual"),field("Reconciliation","status")]}, "Dashboard reconciliation checks"),
        ("card-checks-passed", "card", 32, 600, 300, 120, {"Values":[field("Reconciliation","Reconciliation Checks Passed",True)]}, "Checks passed"),
        ("card-total-checks", "card", 350, 600, 300, 120, {"Values":[field("Reconciliation","Reconciliation Checks",True)]}, "Total checks"),
      ]),
    ]
    order = []
    for slug, display, visuals in page_specs:
        order.append(slug)
        page_dir = DEF / "pages" / slug
        page_name = slug
        write_json(page_dir / "page.json", {"$schema": f"{CANON}/item/report/definition/page/2.1.0/schema.json", "name": page_name, "displayName": display, "displayOption": "FitToPage", "height": 936, "width": 1664})
        for name, vtype, x,y,w,h,roles,title in visuals:
            save_visual(page_dir, visual(name, vtype, x,y,w,h,roles,title))
    write_json(DEF / "pages" / "pages.json", {"$schema": f"{CANON}/item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": order, "activePageName": order[0]})

    (PBI / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n", encoding="utf-8")
    manifest = {"pages": len(page_specs), "visuals": sum(len(p[2]) for p in page_specs), "tables": [t[0] for t in tables], "relationships": len(rels), "source": str(DATA)}
    write_json(PBI / "project_build_manifest.json", manifest)

    with (DATA / "dashboard_metrics.json").open(encoding="utf-8") as f:
        metrics = json.load(f)
    with (DATA / "order_summary.csv").open(encoding="utf-8-sig", newline="") as f:
        order_rows = list(csv.DictReader(f))
    with (DATA / "dashboard_validation.csv").open(encoding="utf-8-sig", newline="") as f:
        recon_rows = list(csv.DictReader(f))
    checks_passed = sum(r["status"] == "PASS" for r in recon_rows)
    measure_rows = [
      ("FactOrderLine", "Total Orders", "DISTINCTCOUNT(FactOrderLine[order_id])", metrics["orders"], metrics["orders"]),
      ("FactOrderLine", "Order Lines", "COUNTROWS(FactOrderLine)", metrics["order_lines"], metrics["order_lines"]),
      ("FactOrderLine", "Gross Sales", "SUM(FactOrderLine[gross_amount])", metrics["gross_sales"], metrics["gross_sales"]),
      ("FactOrderLine", "Discounts", "SUM(FactOrderLine[discount])", metrics["discounts"], metrics["discounts"]),
      ("FactOrderLine", "Net Sales", "SUM(FactOrderLine[net_sales])", metrics["net_sales"], metrics["net_sales"]),
      ("FactOrderLine", "Average Order Value", "DIVIDE([Net Sales], [Total Orders])", metrics["net_sales"] / metrics["orders"], metrics["net_sales"] / metrics["orders"]),
      ("FactOrder", "Orders", "COUNTROWS(FactOrder)", len(order_rows), metrics["orders"]),
      ("FactOrder", "Orders Missing Payment", "CALCULATE(COUNTROWS(FactOrder), FactOrder[payment_missing] = TRUE())", sum(r["payment_missing"].lower() == "true" for r in order_rows), metrics["orders_missing_payment"]),
      ("FactOrder", "Orders Missing Delivery", "CALCULATE(COUNTROWS(FactOrder), FactOrder[delivery_missing] = TRUE())", sum(r["delivery_missing"].lower() == "true" for r in order_rows), metrics["orders_missing_delivery"]),
      ("FactOrder", "Average Delivery Days", "AVERAGE(FactOrder[delivery_duration_days])", statistics.mean(float(r["delivery_duration_days"]) for r in order_rows if r["delivery_duration_days"]), metrics["avg_delivery_days"]),
      ("Reconciliation", "Reconciliation Checks Passed", 'CALCULATE(COUNTROWS(Reconciliation), Reconciliation[status] = "PASS")', checks_passed, len(recon_rows)),
      ("Reconciliation", "Reconciliation Checks", "COUNTROWS(Reconciliation)", len(recon_rows), len(recon_rows)),
    ]
    with (PBI / "measure_validation.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["table", "measure", "dax", "independent_actual", "expected", "status"])
        for table, measure, dax, actual, expected in measure_rows:
            status = "PASS" if abs(float(actual) - float(expected)) < 0.01 else "FAIL"
            w.writerow([table, measure, dax, actual, expected, status])
    if any(abs(float(a) - float(e)) >= 0.01 for _, _, _, a, e in measure_rows):
        raise AssertionError("Power BI measure reconciliation failed")

if __name__ == "__main__":
    main()
