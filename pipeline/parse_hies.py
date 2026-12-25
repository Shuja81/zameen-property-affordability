"""Typical urban household budget by city, from the PBS Household Integrated
Economic Survey (HIES). Writes data/external/household.csv.

"Typical" is the 4th consumption quintile of the province's urban households:
the middle urban household falls in it, because urban households sit high in
the national ranking. Islamabad is not reported separately, so it uses urban
Punjab.

The survey ran in 2018-19 and 2024-25. The 2022 figure is placed between the two
in proportion to how far consumer prices had moved by mid-2022. It is an
estimate, not a measurement.

Source files (https://www.pbs.gov.pk/hies/), saved under raw/pbs/:
  hies_dl/TABLE_11-2.xls   income, 2018-19
  hies_dl2/Table_11-1.xls  income, 2024-25
  hies_dl2/TABLE_19-2.xls, TABLE_19-1.xls   fuel and lighting
  hies_dl/TABLE_21-2.xls,  TABLE_21-1.xls   health and education
"""
import math
import re
from pathlib import Path

import openpyxl
import pandas as pd
import xlrd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw/pbs"

ITEMS = {  # column: (2018-19 file, 2024-25 file, label of the rupee row)
    "income": ("hies_dl/TABLE_11-2.xls", "hies_dl2/Table_11-1.xls", r"average monthly income"),
    "utilities": ("hies_dl2/TABLE_19-2.xls", "hies_dl2/TABLE_19-1.xls", r"average monthly expenditure"),
    "school_health": ("hies_dl/TABLE_21-2.xls", "hies_dl/TABLE_21-1.xls", r"average total\.? expenditure"),
}
CITIES = {"Islamabad": r"PUNJAB\s+URBAN", "Lahore": r"PUNJAB\s+URBAN",
          "Karachi": r"SINDH\s+URBAN", "Peshawar": r"KP\s+URBAN"}
Q4 = 4  # numbers in a row are: all, 1st, 2nd, 3rd, 4th, 5th


def q4_value(path, region, label):
    """The 4th-quintile rupee figure in the first matching row after the region heading."""
    sheet = xlrd.open_workbook(RAW / path).sheet_by_index(0)
    inside = False
    for i in range(sheet.nrows):
        cells = [c for c in sheet.row_values(i) if c != ""]
        if not cells or not isinstance(cells[0], str):
            continue
        text = cells[0].strip()
        if re.fullmatch(region, text):
            inside = True
        elif inside and re.match(label, text, re.I):
            return float([c for c in cells[1:] if isinstance(c, float)][Q4])
    raise ValueError(f"{path}: no '{label}' row under {region}")


def mean_cpi():
    """CPI for the two survey years and for the months most 2022 ads were posted."""
    wb = openpyxl.load_workbook(RAW / "hies_dl2/3.indices_and_growth_rates_historical.xlsx",
                                read_only=True, data_only=True)
    cpi = {}
    for name in ("Historical Indices", "Historical Indices 2015-16"):
        for r in wb[name].iter_rows(values_only=True):
            if isinstance(r[0], int) and isinstance(r[1], int):
                cpi[f"{r[0]}-{r[1]:02d}"] = r[2]
    s = pd.Series(cpi).sort_index()
    return s["2018-07":"2019-06"].mean(), s["2022-06":"2022-09"].mean(), s["2024-07":"2025-06"].mean()


cpi19, cpi22, cpi25 = mean_cpi()
weight = math.log(cpi22 / cpi19) / math.log(cpi25 / cpi19)

rows = []
for city, region in CITIES.items():
    old = {k: q4_value(a, region, lab) for k, (a, _, lab) in ITEMS.items()}
    new = {k: q4_value(b, region, lab) for k, (_, b, lab) in ITEMS.items()}
    rows.append({"city": city, "year": 2019, **{k: round(v) for k, v in old.items()},
                 "basis": "HIES 2018-19"})
    rows.append({"city": city, "year": 2022,
                 **{k: round(old[k] * (new[k] / old[k]) ** weight) for k in ITEMS},
                 "basis": f"estimate, {weight:.2f} of the way to HIES 2024-25"})

out = pd.DataFrame(rows)
out.to_csv(ROOT / "data/external/household.csv", index=False)
print(out.to_string(index=False))
