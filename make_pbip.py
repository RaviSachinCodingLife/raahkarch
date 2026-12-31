"""Builds powerbi/pbip/RaahKharch.pbip with the data stored inside it. Run: python make_pbip.py"""
import json, zlib, base64, pathlib
import pandas as pd

root = pathlib.Path("powerbi/dashboard")
def save(path, obj):
    p = root / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1), encoding="utf-8")

def table(name, df, types, measures=()):
    rows = df.astype(str).values.tolist()
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    b64 = base64.b64encode(c.compress(json.dumps(rows).encode()) + c.flush()).decode()
    cols = ", ".join(f'"{n}"' for n in df.columns)
    casts = ", ".join(f'{{"{n}", {m}}}' for n, (_, m) in types.items())
    m = ["let",
         f'    Rows = Json.Document(Binary.Decompress(Binary.FromText("{b64}", BinaryEncoding.Base64), Compression.Deflate)),',
         f'    Source = Table.FromRows(Rows, {{{cols}}}),',
         f'    Typed = Table.TransformColumnTypes(Source, {{{casts}}}, "en-US")',
         "in", "    Typed"]
    t = {"name": name,
         "columns": [{"name": n, "dataType": d, "sourceColumn": n, "summarizeBy": "none"} for n, (d, _) in types.items()],
         "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": m}}]}
    if measures:
        t["measures"] = [{"name": n, "expression": e, "formatString": f} for n, e, f in measures]
    return t

text, num, whole, date = ("string", "type text"), ("double", "type number"), ("int64", "Int64.Type"), ("dateTime", "type date")
trips = table("trips", pd.read_csv("powerbi/trips.csv"),
    {"TripID": whole, "Date": date, "Vehicle": text, "DistanceKm": num, "Plazas": whole, "FastagToll": num, "UpiToll": num},
    [("Total Trips", "COUNTROWS(trips)", "#,0"),
     ("Total FASTag Toll", "SUM(trips[FastagToll])", "#,0"),
     ("Total UPI Toll", "SUM(trips[UpiToll])", "#,0"),
     ("FASTag Saving", "[Total UPI Toll] - [Total FASTag Toll]", "#,0"),
     ("Avg Toll per Km", "DIVIDE([Total FASTag Toll], SUM(trips[DistanceKm]))", "0.00")])
vehicles = table("vehicles", pd.read_csv("powerbi/vehicles.csv"), {"Vehicle": text, "Factor": num})

save("RaahKharch.pbip", {"version": "1.0", "artifacts": [{"report": {"path": "RaahKharch.Report"}}], "settings": {"enableAutoRecovery": True}})
save("RaahKharch.SemanticModel/definition.pbism", {"version": "1.0", "settings": {}})
save("RaahKharch.SemanticModel/model.bim", {"compatibilityLevel": 1567, "model": {
    "culture": "en-US", "defaultPowerBIDataSourceVersion": "powerBI_V3", "tables": [trips, vehicles],
    "relationships": [{"name": "trips_vehicles", "fromTable": "trips", "fromColumn": "Vehicle", "toTable": "vehicles", "toColumn": "Vehicle"}]}})
S = "https://developer.microsoft.com/json-schemas/fabric/item/report/"
R = "RaahKharch.Report/"
PAGE = "a1b2c3d4e5f6a7b8c9d0"
save(R + "definition.pbir", {"$schema": S + "definitionProperties/2.0.0/schema.json", "version": "4.0",
     "datasetReference": {"byPath": {"path": "../RaahKharch.SemanticModel"}}})
save(R + "definition/version.json", {"$schema": S + "definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
save(R + "definition/report.json", {"$schema": S + "definition/report/3.2.0/schema.json", "themeCollection": {}})
save(R + "definition/pages/pages.json", {"$schema": S + "definition/pagesMetadata/1.0.0/schema.json",
     "pageOrder": [PAGE], "activePageName": PAGE})
save(R + f"definition/pages/{PAGE}/page.json", {"$schema": S + "definition/page/2.1.0/schema.json",
     "name": PAGE, "displayName": "Overview", "displayOption": "FitToPage", "width": 1280, "height": 720})

count = 0
def visual(kind, x, y, w, h, roles):
    global count
    count += 1
    name = f"{count:020x}"
    state = {}
    for role, (tbl, field, is_measure) in roles.items():
        state[role] = {"projections": [{"field": {("Measure" if is_measure else "Column"): {
            "Expression": {"SourceRef": {"Entity": tbl}}, "Property": field}},
            "queryRef": f"{tbl}.{field}", "nativeQueryRef": field}]}
    save(R + f"definition/pages/{PAGE}/visuals/{name}/visual.json", {
        "$schema": S + "definition/visualContainer/2.7.0/schema.json", "name": name,
        "position": {"x": x, "y": y, "z": count, "width": w, "height": h, "tabOrder": count},
        "visual": {"visualType": kind, "query": {"queryState": state}}})

for i, m in enumerate(["Total Trips", "Total FASTag Toll", "Total UPI Toll", "FASTag Saving"]):
    visual("cardVisual", 20 + i * 315, 20, 295, 130, {"Data": ("trips", m, True)})
visual("clusteredColumnChart", 20, 170, 610, 330, {"Category": ("vehicles", "Vehicle", False), "Y": ("trips", "Total FASTag Toll", True)})
visual("donutChart", 650, 170, 610, 330, {"Category": ("vehicles", "Vehicle", False), "Y": ("trips", "Total Trips", True)})
visual("lineChart", 20, 515, 930, 190, {"Category": ("trips", "Date", False), "Y": ("trips", "Total FASTag Toll", True)})
visual("slicer", 970, 515, 290, 190, {"Values": ("vehicles", "Vehicle", False)})

