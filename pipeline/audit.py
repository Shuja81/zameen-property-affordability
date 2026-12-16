"""Profiles the RAW files before cleaning, so every cleaning rule has evidence behind it.
Writes data/clean/audit_*.csv and docs/analysis/audit_*.png. Run: python pipeline/audit.py
"""
from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT, CSV = ROOT / "docs/analysis", ROOT / "data/clean"
OUT.mkdir(parents=True, exist_ok=True)
NAVY = "#1F3A5F"
a = pd.read_csv(ROOT / "raw/zameen2019/Property.csv", sep=";", low_memory=False)
b = pd.read_csv(ROOT / "raw/zameen2022/extracted/property_details_202209130130.csv", low_memory=False)

rows = []
for year, df in (("2019", a), ("2022", b)):
    for c in df.columns:
        s = df[c]
        rows.append(dict(snapshot=year, column=c, dtype=str(s.dtype), missing=int(s.isna().sum()),
                         missing_pct=round(s.isna().mean() * 100, 1), distinct=int(s.nunique()),
                         zeros=int((s == 0).sum()) if s.dtype.kind in "if" else 0))
prof = pd.DataFrame(rows)
prof.to_csv(CSV / "audit_column_profile.csv", index=False)


def text_price(t):
    m = re.match(r"PKR\s*([\d.]+)\s*(Thousand|Lakh|Crore|Arab)?", str(t))
    if not m:
        return np.nan
    return float(m.group(1)) * {"Thousand": 1e3, "Lakh": 1e5, "Crore": 1e7, "Arab": 1e9, None: 1}[m.group(2)]


tp = b.price_1.map(text_price)
ok = tp.notna() & (b.price > 0)
match = ((tp[ok] - b.price[ok]).abs() / b.price[ok]) <= 0.01
checks = [
    ("2022 numeric price agrees with text price (within 1%)", f"{int(match.sum()):,} of {int(ok.sum()):,}"),
    ("2022 amenities column holds price text instead of amenities", f"{int(b.amenities.astype(str).str.startswith('PKR').sum()):,}"),
    ("2022 houses with 0 bedrooms (means not stated)", f"{int((b.bedrooms == 0).sum()):,}"),
    ("2022 houses with 0 baths (means not stated)", f"{int((b.baths == 0).sum()):,}"),
    ("2022 listings without agency", f"{int(b.agency_id.isna().sum()):,}"),
    ("2022 repeated coordinates+price+area+bedrooms", f"{int(b.duplicated(['latitude','longitude','price','area','bedrooms']).sum()):,}"),
    ("2019 exact repeats ignoring property_id", f"{int(a.drop(columns='property_id').duplicated().sum()):,}"),
    ("2019 price equal to zero", f"{int((a.price == 0).sum()):,}"),
    ("2022 price range (PKR)", f"{int(b.price.min()):,} to {int(b.price.max()):,}"),
]
units = b.area.astype(str).str.extract(r"(Marla|Kanal|Sq\. Yd\.)")[0].value_counts()
checks += [(f"2022 areas written in {u}", f"{n:,}") for u, n in units.items()]
pd.DataFrame(checks, columns=["check", "result"]).to_csv(CSV / "audit_checks.csv", index=False)
print(pd.DataFrame(checks, columns=["check", "result"]).to_string(index=False))

worst = prof[prof.missing_pct > 0].sort_values("missing_pct")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.barh(worst.snapshot + "  " + worst.column, worst.missing_pct, color=NAVY)
ax.set_title("Raw data: share of missing values by column", loc="left", fontweight="bold"); ax.set_xlabel("% missing")
plt.tight_layout(); plt.savefig(OUT / "audit_missing.png", dpi=170)
