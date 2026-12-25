"""Validate Power BI project structure, PBIR JSON schemas, references and measure totals."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import requests
from jsonschema import validators
from jsonschema.validators import RefResolver

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "reports" / "powerbi"
STEM = "QuickCart_Executive_Dashboard"
REPORT = PBI / f"{STEM}.Report"
MODEL = PBI / f"{STEM}.SemanticModel"

def main() -> None:
    urls: dict[str, dict] = {}
    paths = [PBI / f"{STEM}.pbip", REPORT / "definition.pbir", MODEL / "definition.pbism"]
    paths += list((REPORT / "definition").rglob("*.json"))
    for path in paths:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
        schema_url = doc.get("$schema")
        if not schema_url:
            raise ValueError(f"Missing $schema in {path}")
        if schema_url not in urls:
            response = requests.get(schema_url, timeout=30)
            response.raise_for_status()
            urls[schema_url] = response.json()
        schema = urls[schema_url]
        validator_cls = validators.validator_for(schema)
        def fetch_schema(uri: str) -> dict:
            response = requests.get(uri, timeout=30)
            if response.status_code == 404 and uri.startswith("https://developer.microsoft.com/json-schemas/fabric/"):
                raw_uri = uri.replace("https://developer.microsoft.com/json-schemas/fabric/", "https://raw.githubusercontent.com/microsoft/json-schemas/main/fabric/").replace("schema.embedded.json", "schema-embedded.json")
                response = requests.get(raw_uri, timeout=30)
            response.raise_for_status()
            try:
                return response.json()
            except ValueError as exc:
                raise ValueError(f"Referenced schema is not JSON: {uri}; HTTP {response.status_code}; {response.text[:100]}") from exc
        resolver = RefResolver(base_uri=schema_url, referrer=schema, handlers={"https": fetch_schema, "http": fetch_schema})
        errors = sorted(validator_cls(schema, resolver=resolver).iter_errors(doc), key=lambda e: list(e.path))
        if errors:
            error = errors[0]
            raise ValueError(f"Schema failure in {path}: {'/'.join(map(str, error.path))}: {error.message}")

    pbip = json.loads((PBI / f"{STEM}.pbip").read_text(encoding="utf-8"))
    report = REPORT
    assert (report / "definition.pbir").exists()
    pbir = json.loads((report / "definition.pbir").read_text(encoding="utf-8"))
    model_ref = (report / pbir["datasetReference"]["byPath"]["path"]).resolve()
    if model_ref != MODEL.resolve():
        raise ValueError("definition.pbir points at the wrong semantic model folder")

    pages_meta = json.loads((report / "definition" / "pages" / "pages.json").read_text(encoding="utf-8"))
    page_dirs = {p.name for p in (report / "definition" / "pages").iterdir() if p.is_dir()}
    if set(pages_meta["pageOrder"]) != page_dirs:
        raise ValueError("PBIR pageOrder does not match page folders")

    table_files = list((MODEL / "definition" / "tables").glob("*.tmdl"))
    table_cols: dict[str, set[str]] = {}
    table_measures: dict[str, set[str]] = {}
    for table_file in table_files:
        text = table_file.read_text(encoding="utf-8")
        m = re.search(r"^table '((?:''|[^'])+)'", text, re.M)
        if not m:
            raise ValueError(f"Missing table declaration: {table_file}")
        table = m.group(1).replace("''", "'")
        table_cols[table] = {x.replace("''", "'") for x in re.findall(r"^\tcolumn '((?:''|[^'])+)'", text, re.M)}
        table_measures[table] = {x.replace("''", "'") for x in re.findall(r"^\tmeasure '((?:''|[^'])+)'", text, re.M)}
    if not table_files:
        raise ValueError("No TMDL tables found")

    visuals = list((report / "definition" / "pages").glob("*/visuals/*/visual.json"))
    for visual_path in visuals:
        visual = json.loads(visual_path.read_text(encoding="utf-8"))
        if visual["name"] != visual_path.parent.name:
            raise ValueError(f"Visual name does not match its folder: {visual_path}")
        for role in visual.get("visual", {}).get("query", {}).get("queryState", {}).values():
            for projection in role.get("projections", []):
                field = projection.get("field", {})
                kind = "Measure" if "Measure" in field else "Column" if "Column" in field else None
                if kind:
                    obj = field[kind]
                    table = obj["Expression"]["SourceRef"]["Entity"]
                    prop = obj["Property"]
                    available = table_measures.get(table, set()) if kind == "Measure" else table_cols.get(table, set())
                    if prop not in available:
                        raise ValueError(f"Unknown {kind.lower()} reference {table}.{prop} in {visual_path}")

    for file in table_files:
        text = file.read_text(encoding="utf-8")
        for raw_path in re.findall(r'File\.Contents\("([^"]+)"\)', text):
            if not Path(raw_path).exists():
                raise FileNotFoundError(f"Power Query source does not exist: {raw_path}")
    rel_text = (MODEL / "definition" / "relationships.tmdl").read_text(encoding="utf-8")
    relationship_count = len(re.findall(r"^relationship ", rel_text, re.M))

    with (PBI / "measure_validation.csv").open(encoding="utf-8-sig", newline="") as f:
        measure_rows = list(csv.DictReader(f))
    failed = [r["measure"] for r in measure_rows if r["status"] != "PASS"]
    if failed:
        raise ValueError(f"Measure reconciliation failed: {failed}")

    result = {"status": "PASS", "json_schema_files": len(paths), "pages": len(page_dirs),
              "visuals": len(visuals), "tables": sorted(table_cols), "relationships": relationship_count,
              "measures": len(measure_rows), "measures_independently_reconciled": len(measure_rows),
              "desktop_opened": False, "desktop_open_note": "The native computer-use bridge was unavailable in this session."}
    (PBI / "powerbi_validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
