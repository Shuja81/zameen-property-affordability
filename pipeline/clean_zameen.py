"""Zameen cleaning pipeline: raw 2019 + 2022 files -> one clean table for Tableau.

Run from the project root:  python pipeline/clean_zameen.py
Outputs (data/clean/): zameen_clean.csv, cleaning_log.csv, dq_scorecard.csv
Every step appends (step, rule, rows_before, rows_after) to the cleaning log.
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW19 = ROOT / "raw/zameen2019/Property.csv"
RAW22 = ROOT / "raw/zameen2022/extracted"
OUT = ROOT / "data/clean"
OUT.mkdir(parents=True, exist_ok=True)
CITIES = ["Lahore", "Karachi", "Islamabad", "Peshawar"]
SQFT_PER_MARLA = 225  # Zameen.com definition (25 sq yd). Sensitivity: 272.25.
log = []


def step(name, rule, before, after):
    log.append(dict(step=name, rule=rule, rows_before=before, rows_after=after))
    print(f"{name:<28} {before:>8} -> {after:>8}  {rule}")


def to_marla(area, unit_col=None):
    """'1 Kanal' / '5 Marla' / '120 Sq. Yd.' -> marla (1 kanal=20 marla, 25 sq yd=1 marla)."""
    num = area.str.extract(r"([\d.,]+)")[0].str.replace(",", "").astype(float)
    unit = area.str.strip().str.split().str[-1].str.lower()
    factor = unit.map({"marla": 1.0, "kanal": 20.0, "yd.": 1 / 25})
    return num * factor, unit.map({"marla": "Marla", "kanal": "Kanal", "yd.": "Sq. Yd."})


# ---- 1. Load ---------------------------------------------------------------
a = pd.read_csv(RAW19, sep=";")
b = pd.read_csv(RAW22 / "property_details_202209130130.csv")
step("1a load 2019", "sep=';' (Kaggle preview misreads it)", len(a), len(a))
step("1b load 2022", "details table, comma separated", len(b), len(b))
raw_counts = {"2019": len(a), "2022": len(b)}

# ---- 2. Scope: houses in the four 2022 cities -------------------------------
n = len(a)
a = a[(a.property_type == "House") & a.city.isin(CITIES)].copy()
step("2 scope 2019", "houses in Lahore/Karachi/Islamabad/Peshawar only (2022 is houses only)", n, len(a))

# ---- 3. Harmonise schema ----------------------------------------------------
a["snapshot_year"] = 2019
a["date"] = pd.to_datetime(a.date_added, format="%m-%d-%Y", errors="coerce")
a = a.rename(columns={"province_name": "province"})
a["description"] = np.nan
a["agency_id"] = np.nan
b["snapshot_year"] = 2022
b["date"] = pd.to_datetime(b.date_added, format="%m/%d/%Y", errors="coerce")
b = b.rename(columns={"_type": "property_type", "_purpose": "purpose", "_agency": "agency", "_agent": "agent"})
cols = ["property_id", "snapshot_year", "date", "province", "city", "location", "property_type", "purpose",
        "price", "area", "bedrooms", "baths", "latitude", "longitude", "agency", "agent", "page_url", "description"]
df = pd.concat([a[cols], b[cols]], ignore_index=True)
step("3 merge years", "union on matching columns + snapshot_year; dates parsed (2019 MM-DD-YYYY, 2022 M/D/YYYY)", len(a) + len(b), len(df))

# ---- 4. Nearby amenities (2022) ---------------------------------------------
poi = pd.read_csv(RAW22 / "nearby_pois_202209130130.csv", usecols=["property_id", "type"])
cnt = poi.pivot_table(index="property_id", columns="type", aggfunc=len, fill_value=0, observed=True)
cnt.columns = [f"nearby_{c.lower()}s" for c in cnt.columns]
n = len(df)
df = df.merge(cnt, how="left", left_on="property_id", right_index=True)
# the nearby-places table belongs to 2022 only; a few 2019 ids collide with 2022 ids
df.loc[df.snapshot_year != 2022, list(cnt.columns)] = np.nan
step("4 join nearby places", "count schools/hospitals/parks/restaurants per property (2022 only)", n, len(df))

# ---- 5. Duplicates ----------------------------------------------------------
n = len(df)
df = df.drop_duplicates(["snapshot_year", "property_id"])
step("5a duplicate IDs", "same property_id within a snapshot (a listing live in both years is kept)", n, len(df))
n = len(df)
key = ["snapshot_year", "latitude", "longitude", "price", "area", "bedrooms", "purpose", "agent", "description"]
df = df.drop_duplicates(key)
step("5b duplicate listings", "same coords+price+area+beds+agent(+description 2022): same ad posted twice", n, len(df))

# ---- 6. Units -> marla ------------------------------------------------------
n = len(df)
df["area_marla"], df["area_unit_original"] = to_marla(df.area)
df = df[df.area_marla > 0]
step("6 area to marla", f"1 kanal=20 marla; 25 sq yd=1 marla ({SQFT_PER_MARLA} sq ft marla); drop unparsable/zero", n, len(df))

# ---- 7. Price ---------------------------------------------------------------
n = len(df)
df = df[df.price > 0]
step("7 invalid price", "drop price <= 0 (numeric price column used)", n, len(df))

# ---- 8. Missing values ------------------------------------------------------
df["agency"] = df.agency.fillna("Individual seller")
df["agent"] = df.agent.fillna("Unknown")
for c in ("bedrooms", "baths"):
    df[c] = df[c].replace(0, np.nan)
step("8 missing values", "blank agency -> 'Individual seller'; 0 bedrooms/baths -> null; broken amenities column dropped", len(df), len(df))

# agency names: an e-mail address is not a name, and one firm is spelt several ways
df.loc[df.agency.str.contains("@", regex=False), "agency"] = "Unnamed agency"
df.loc[df.agency.str.match(r"(?i)syed brothers\b.*ltd"), "agency"] = "Syed Brothers"
step("8b agency names", "e-mail typed as agency -> 'Unnamed agency'; Syed Brothers spellings/branches merged", len(df), len(df))

# ---- 9. Derived fields ------------------------------------------------------
df["year"] = df.date.dt.year
df["month"] = df.date.dt.month
df["quarter"] = df.date.dt.quarter
df["year_month"] = df.date.dt.strftime("%Y-%m")
df["price_per_marla"] = df.price / df.area_marla
df["size_band"] = pd.cut(df.area_marla, [0, 5, 10, 20, np.inf], right=False,
                         labels=["Under 5 marla", "5-10 marla", "10-20 marla", "1 kanal+"])
# ASCII, not '<=5': keeps the label identical in every export format
df["size_band"] = df.size_band.astype(str)
df["price_per_marla_272"] = df.price / (df.area_marla * SQFT_PER_MARLA / 272.25)  # sensitivity check
txt = df.description.fillna("").str.lower()
for kw in ("corner", "brand new", "furnished"):
    df["kw_" + kw.replace(" ", "_")] = txt.str.contains(kw)
step("9 derived fields", "price/marla, size band, date parts, 272.25 sq ft sensitivity, keyword flags", len(df), len(df))

# ---- 10. Outliers (flag, not drop) -------------------------------------------
g = df.groupby(["city", "purpose", "size_band", "snapshot_year"])["price_per_marla"]
q1, q3 = g.transform(lambda s: s.quantile(.25)), g.transform(lambda s: s.quantile(.75))
iqr = q3 - q1
df["is_outlier"] = (df.price_per_marla < q1 - 1.5 * iqr) | (df.price_per_marla > q3 + 1.5 * iqr)
step("10 outlier flag", "IQR x1.5 on price/marla per city, purpose, size band, year (flagged, kept)", len(df), len(df))

# ---- 11. Optional CPI join (data/external/cpi.csv: year_month,cpi) ------------
cpi = ROOT / "data/external/cpi.csv"
if cpi.exists():
    c = pd.read_csv(cpi)[["year_month", "cpi"]]
    df = df.merge(c, on="year_month", how="left")
    base = c.loc[c.year_month == c.year_month.max(), "cpi"].iloc[0]
    df["price_per_marla_real"] = df.price_per_marla * base / df.cpi
    step("11 CPI adjust", "real price = nominal * CPI(latest)/CPI(month)", len(df), len(df))
else:
    step("11 CPI adjust", "SKIPPED: data/external/cpi.csv not present yet", len(df), len(df))

# ---- Save + scorecard -------------------------------------------------------
df["listing_count"] = 1
# Tableau reads the CSV by column position, so CPI columns go last
late = [c for c in ("cpi", "price_per_marla_real") if c in df.columns]
df = df[[c for c in df.columns if c not in late] + late]
df.drop(columns=["area", "description"]).to_csv(OUT / "zameen_clean_python.csv", index=False)  # cross-check only; the Prep flow writes zameen_clean.csv
pd.DataFrame(log).to_csv(OUT / "cleaning_log.csv", index=False)
sc = []
for y, raw in raw_counts.items():
    d = df[df.snapshot_year == int(y)]
    sc.append(dict(snapshot=y, raw_rows=raw, clean_rows=len(d),
                   agency_individual_pct=round((d.agency == "Individual seller").mean() * 100, 1),
                   bedrooms_null_pct=round(d.bedrooms.isna().mean() * 100, 1),
                   outlier_pct=round(d.is_outlier.mean() * 100, 1)))
pd.DataFrame(sc).to_csv(OUT / "dq_scorecard.csv", index=False)
print(pd.DataFrame(sc).to_string(index=False))
print("saved", len(df), "rows")
