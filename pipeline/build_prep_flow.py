"""Writes prep/zameen_cleaning.tfl, the Tableau Prep Builder flow that cleans the Zameen data.

The flow does the cleaning; this script only lays out its steps. Open the .tfl in Prep to see or
edit them.  Run:  python pipeline/build_prep_flow.py
"""
import json
import uuid
import zipfile
from pathlib import Path

import csv

ROOT = Path(__file__).resolve().parent.parent
FLOW = ROOT / "prep/zameen_cleaning.tfl"
OUTPUT = ROOT / "data/clean/zameen_clean.csv"
RAW22 = ROOT / "raw/zameen2022/extracted"
with open(ROOT / "data/external/cpi.csv", newline="", encoding="utf-8") as f:
    CPI_BASE = max((r["year_month"], float(r["cpi"])) for r in csv.DictReader(f))[1]

nodes, connections, initial, layout = {}, {}, [], {}


def uid():
    return str(uuid.uuid4())


def node(kind, name, base, col, row, **extra):
    n = {"nodeType": kind, "name": name, "id": uid(), "baseType": base, "nextNodes": [],
         "serialize": False, "description": None, **extra}
    nodes[n["id"]] = n
    layout[n["id"]] = {"color": {"hexCss": "#1F3A5F", "rgba": ["31", "58", "95", "1"]}, "position": {"x": col, "y": row}}
    return n


def link(a, b, namespace="Default"):
    a["nextNodes"].append({"namespace": "Default", "nextNodeId": b["id"], "nextNamespace": namespace})


def load(name, path, sep, fields, col, row):
    cid = uid()
    connections[cid] = {"connectionType": ".v1.SqlConnection", "id": cid, "name": path.name, "isPackaged": False,
                        "connectionAttributes": {"class": "textscan", "filename": path.as_posix()}}
    n = node(".v1.LoadCsv", name, "input", col, row, connectionId=cid, connectionAttributes={},
             fields=[{"name": f, "type": t, "collation": None} for f, t in fields], actions=[],
             debugModeRowLimit=None, originalDataTypes={}, randomSampling=None, updateTimestamp=0,
             restrictedFields={}, userRenamedFields={}, selectedFields=None, filters=None, separator=sep,
             locale="en_US", charSet="UTF-8", containsHeaders=True, textQualifier='"')
    initial.append(n["id"])
    return n


# actions that go inside a cleaning step
def calc(column, expression):
    # Prep's editor reads an expression wrapped only in { } as a parameter name, so bracket grouped calculations
    if expression.startswith("{"):
        expression = f"({expression})"
    return (".v1.AddColumn", f"Calculate {column}", {"columnName": column, "expression": expression})


def keep(expression, name):
    return (".v1.FilterOperation", name, {"filterExpression": expression})


def rename(old, new):
    return (".v1.RenameColumn", f"Rename {old} to {new}", {"columnName": old, "rename": new})


def drop(*columns):
    return (".v1.RemoveColumns", "Remove " + ", ".join(columns), {"columnNames": list(columns)})


def step(name, actions, col, row):
    """A cleaning step: a container holding its actions in order."""
    inner, previous, first = {}, None, None
    for kind, label, extra in actions:
        a = {"nodeType": kind, "name": label, "id": uid(), "baseType": "transform", "nextNodes": [],
             "serialize": False, "description": None, **extra}
        inner[a["id"]] = a
        if previous:
            link(previous, a)
        first, previous = first or a, a
    return node(".v1.Container", name, "container", col, row, loomContainer={
        "parameters": {"parameters": {}}, "initialNodes": [first["id"]], "nodes": inner,
        "connections": {}, "connectionIds": []})


def super_node(kind, name, action_kind, col, row, **extra):
    action = {"nodeType": action_kind, "name": name, "id": uid(), "baseType": "transform", "nextNodes": [],
              "serialize": False, "description": None, **extra}
    return node(kind, name, "superNode", col, row, beforeActionAnnotations=[], afterActionAnnotations=[], actionNode=action)


def join(name, left, right, keys, col, row):
    j = super_node(".v2018_2_3.SuperJoin", name, ".v1.SimpleJoin", col, row, joinType="left",
                   conditions=[{"leftExpression": f"[{k}]", "rightExpression": f"[{k}]", "comparator": "=="} for k in keys])
    link(left, j, "Left")
    link(right, j, "Right")
    return j


def chain(*steps):
    for a, b in zip(steps, steps[1:]):
        link(a, b)
    return steps[-1]


S, I, R = "string", "integer", "real"

# ---- 1-3 load, scope, common columns ----------------------------------------
raw19 = load("1 Zameen 2019", ROOT / "raw/zameen2019/Property.csv", ";", [
    ("property_id", I), ("location_id", I), ("page_url", S), ("property_type", S), ("price", R), ("location", S),
    ("city", S), ("province_name", S), ("latitude", R), ("longitude", R), ("baths", I), ("area", S),
    ("purpose", S), ("bedrooms", I), ("date_added", S), ("agency", S), ("agent", S)], 0, 0)
fix19 = step("2 Houses in 4 cities (2019)", [
    keep('[property_type] = "House" AND ([city] = "Lahore" OR [city] = "Karachi" OR [city] = "Islamabad" OR [city] = "Peshawar")',
         "Keep houses in the four cities"),
    calc("snapshot_year", "2019"),
    calc("date", "DATE(DATEPARSE('MM-dd-yyyy', [date_added]))"),
    rename("province_name", "province"),
    drop("location_id", "date_added")], 1, 0)
raw22 = load("1 Zameen 2022", RAW22 / "property_details_202209130130.csv", ",", [
    ("property_id", I), ("location_id", I), ("page_url", S), ("type_id", I), ("_type", S), ("price", R),
    ("price_1", S), ("location", S), ("city_id", I), ("city", S), ("province_id", I), ("province", S),
    ("latitude", R), ("longitude", R), ("baths", I), ("area", S), ("purpose_id", I), ("_purpose", S),
    ("bedrooms", I), ("date_added", S), ("description", S), ("agency_id", I), ("_agency", S), ("agent_id", I),
    ("_agent", S), ("amenities", S)], 0, 1)
fix22 = step("3 Match 2019 columns (2022)", [
    calc("snapshot_year", "2022"),
    calc("date", "DATE(DATEPARSE('M/d/yyyy', [date_added]))"),
    rename("_type", "property_type"), rename("_purpose", "purpose"), rename("_agency", "agency"), rename("_agent", "agent"),
    drop("location_id", "type_id", "price_1", "city_id", "province_id", "purpose_id", "date_added", "agency_id",
         "agent_id", "amenities")], 1, 1)
chain(raw19, fix19)
chain(raw22, fix22)
spaces = [f"Union-Namespace-{uid()}" for _ in range(2)]
union = super_node(".v2018_2_3.SuperUnion", "3 Union both years", ".v1.SimpleUnion", 2, 0,
                   namespaceFieldMappings=[{"namespaceName": s, "fieldMappings": {}} for s in spaces])
link(fix19, union, spaces[0])
link(fix22, union, spaces[1])

# ---- 4 nearby places ---------------------------------------------------------
poi = load("4 Nearby places", RAW22 / "nearby_pois_202209130130.csv", ",", [
    ("poi_id", I), ("property_id", I), ("name", S), ("latitude", R), ("longitude", R), ("type", S)], 0, 2)
flags = step("4 Flag place types", [
    calc("nearby_hospitals", 'IF [type] = "Hospital" THEN 1 ELSE 0 END'),
    calc("nearby_parks", 'IF [type] = "Park" THEN 1 ELSE 0 END'),
    calc("nearby_restaurants", 'IF [type] = "Restaurant" THEN 1 ELSE 0 END'),
    calc("nearby_schools", 'IF [type] = "School" THEN 1 ELSE 0 END')], 1, 2)
counts = super_node(".v2018_2_3.SuperAggregate", "4 Count per property", ".v1.Aggregate", 2, 2,
                    groupByFields=[{"columnName": "property_id", "function": None, "newColumnName": None, "specialFieldType": None}],
                    aggregateFields=[{"columnName": f"nearby_{k}", "function": "SUM", "newColumnName": None, "specialFieldType": None}
                                     for k in ("hospitals", "parks", "restaurants", "schools")])
year = step("4 These belong to 2022", [calc("snapshot_year", "2022")], 3, 2)
chain(poi, flags, counts, year)
joined = join("4 Join nearby places", union, year, ["property_id", "snapshot_year"], 4, 0)

# ---- 5-9 duplicates, units, price, missing values, derived fields ------------
dedupe = step("5 Remove duplicates", [
    drop("property_id-1", "snapshot_year-1"),
    calc("n_id", "{ PARTITION [snapshot_year], [property_id] : { ORDERBY [price] ASC : ROW_NUMBER() } }"),
    keep("[n_id] = 1", "One row per advert ID in each year"),
    calc("n_same", "{ PARTITION [snapshot_year], [latitude], [longitude], [price], [area], [bedrooms], [purpose], [agent], "
                   "[description] : { ORDERBY [property_id] ASC : ROW_NUMBER() } }"),
    keep("[n_same] = 1", "Same advert posted twice"),
    drop("n_id", "n_same")], 5, 0)
units = step("6 Area to marla, 7 Valid price", [
    calc("area_number", 'FLOAT(REPLACE(REGEXP_EXTRACT([area], "([0-9.,]+)"), ",", ""))'),
    calc("area_unit_original", 'IF CONTAINS([area], "Kanal") THEN "Kanal" ELSEIF CONTAINS([area], "Sq. Yd.") '
                               'THEN "Sq. Yd." ELSEIF CONTAINS([area], "Marla") THEN "Marla" END'),
    calc("area_marla", 'IF [area_unit_original] = "Kanal" THEN [area_number] * 20 ELSEIF [area_unit_original] = "Sq. Yd." '
                       'THEN [area_number] * 0.04 ELSEIF [area_unit_original] = "Marla" THEN [area_number] END'),
    keep("[area_marla] > 0", "Area must be above zero"),
    keep("[price] > 0", "Price must be above zero"),
    drop("area_number", "area")], 6, 0)
missing = step("8 Missing values and agency names", [
    calc("agency", 'IF ISNULL([agency]) THEN "Individual seller" ELSEIF CONTAINS([agency], "@") THEN "Unnamed agency" '
                   "ELSEIF REGEXP_MATCH([agency], '(?i)^syed brothers\\b.*ltd.*') THEN \"Syed Brothers\" ELSE [agency] END"),
    calc("agent", 'IFNULL([agent], "Unknown")'),
    calc("bedrooms", "IF [bedrooms] <> 0 THEN [bedrooms] END"),
    calc("baths", "IF [baths] <> 0 THEN [baths] END")], 7, 0)
derived = step("9 Derived fields", [
    calc("year", "YEAR([date])"),
    calc("month", "MONTH([date])"),
    calc("quarter", "DATEPART('quarter', [date])"),
    calc("year_month", 'STR(YEAR([date])) + "-" + IF MONTH([date]) < 10 THEN "0" ELSE "" END + STR(MONTH([date]))'),
    calc("price_per_marla", "[price] / [area_marla]"),
    calc("size_band", 'IF [area_marla] < 5 THEN "Under 5 marla" ELSEIF [area_marla] < 10 THEN "5-10 marla" '
                      'ELSEIF [area_marla] < 20 THEN "10-20 marla" ELSE "1 kanal+" END'),
    calc("price_per_marla_272", "[price] / ([area_marla] * 225 / 272.25)"),
    calc("kw_corner", 'CONTAINS(LOWER(IFNULL([description], "")), "corner")'),
    calc("kw_brand_new", 'CONTAINS(LOWER(IFNULL([description], "")), "brand new")'),
    calc("kw_furnished", 'CONTAINS(LOWER(IFNULL([description], "")), "furnished")'),
    drop("description")], 8, 0)

# ---- 10 outliers: IQR rule with the same interpolated quartiles as a box plot -
G = "[city], [purpose], [size_band], [snapshot_year]"


def quartile(name, q):
    h = f"(([group_n] - 1) * {q})"
    return calc(name, f"{{ FIXED {G} : SUM(IF [group_rank] - 1 = INT({h}) THEN [price_per_marla] * (1 - ({h} - INT({h}))) "
                      f"ELSEIF [group_rank] - 1 = INT({h}) + 1 THEN [price_per_marla] * ({h} - INT({h})) ELSE 0 END) }}")


outliers = step("10 Flag outliers (IQR)", [
    calc("group_rank", f"{{ PARTITION {G} : {{ ORDERBY [price_per_marla] ASC : ROW_NUMBER() }} }}"),
    calc("group_n", f"{{ FIXED {G} : COUNT([price]) }}"),
    quartile("q1", "0.25"), quartile("q3", "0.75"),
    calc("is_outlier", "[price_per_marla] < [q1] - 1.5 * ([q3] - [q1]) OR [price_per_marla] > [q3] + 1.5 * ([q3] - [q1])"),
    drop("group_rank", "group_n", "q1", "q3")], 9, 0)
chain(joined, dedupe, units, missing, derived, outliers)

# ---- 11 inflation and output --------------------------------------------------
cpi = load("11 PBS inflation index", ROOT / "data/external/cpi.csv", ",",
           [("year_month", S), ("cpi", R), ("basis", S)], 9, 2)
priced = join("11 Join inflation", outliers, cpi, ["year_month"], 10, 0)
final = step("11 Real price", [
    calc("price_per_marla_real", f"[price_per_marla] * {CPI_BASE} / [cpi]"),
    calc("listing_count", "1"),
    calc("date_iso", '[year_month] + "-" + IF DAY([date]) < 10 THEN "0" ELSE "" END + STR(DAY([date]))'),
    drop("year_month-1", "basis", "date", "Table Names"),
    rename("date_iso", "date")], 11, 0)
out = node(".v1.WriteToCsv", "Clean listings", "output", 12, 0, csvOutputFile=OUTPUT.as_posix(), separator=",")
chain(priced, final, out)

flow = {"parameters": {"parameters": {}}, "initialNodes": initial, "nodes": nodes, "connections": connections,
        "connectionIds": list(connections), "selection": [], "majorVersion": 1, "minorVersion": 2, "documentId": uid()}
# the dashboard reads the CSV by column position, so fix the order of the output
COLUMNS = ("property_id snapshot_year date province city location property_type purpose price bedrooms baths latitude "
           "longitude agency agent page_url nearby_hospitals nearby_parks nearby_restaurants nearby_schools area_marla "
           "area_unit_original year month quarter year_month price_per_marla size_band price_per_marla_272 kw_corner "
           "kw_brand_new kw_furnished is_outlier listing_count cpi price_per_marla_real").split()
order = {"majorVersion": 1, "minorVersion": 0, "fieldOrdinals": {c: (i + 1) * 100 for i, c in enumerate(COLUMNS)}}
display = {"majorVersion": 1, "minorVersion": 0, "fieldOrder": order, "flowDisplaySettings": {
    "flowSelection": {"type": "", "selectedNodePath": "", "selectedType": ""}, "flowNodeDisplaySettings": layout}}
meta = {"majorVersion": 1, "minorVersion": 0, "flowEntryName": "flow", "displaySettingsEntryName": "displaySettings",
        "isPackagedMaestroDocument": False, "documentFeaturesUsedInDocument": []}
FLOW.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(FLOW, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("flow", json.dumps(flow))
    z.writestr("displaySettings", json.dumps(display))
    z.writestr("maestroMetadata", json.dumps(meta))
print("wrote", FLOW)
