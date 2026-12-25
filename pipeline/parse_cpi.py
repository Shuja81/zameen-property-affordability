"""Write data/external/cpi.csv (monthly national CPI, base 2015-16) from the PBS
historical index workbook.

Source: https://www.pbs.gov.pk/wp-content/uploads/2020/07/3.indices_and_growth_rates_historical.xlsx
Save it to raw/pbs/hies_dl2/ before running.
"""
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "raw/pbs/hies_dl2/3.indices_and_growth_rates_historical.xlsx"
OUT = ROOT / "data/external/cpi.csv"

wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
rows = []
for sheet in ("Historical Indices", "Historical Indices 2015-16"):
    for r in wb[sheet].iter_rows(values_only=True):
        year, month, national = r[:3]
        if isinstance(year, int) and isinstance(month, int):
            rows.append((f"{year}-{month:02d}", round(national, 2), "monthly (PBS historical index)"))

cpi = pd.DataFrame(rows, columns=["year_month", "cpi", "basis"])
cpi = cpi.drop_duplicates("year_month").sort_values("year_month")
cpi = cpi[(cpi.year_month >= "2018-07") & (cpi.year_month <= "2022-09")]

expected = len(pd.period_range("2018-07", "2022-09", freq="M"))
assert len(cpi) == expected, f"gap in CPI series: {len(cpi)} of {expected} months"
cpi.to_csv(OUT, index=False)
print(f"{OUT.name}: {len(cpi)} months, {cpi.year_month.iloc[0]} to {cpi.year_month.iloc[-1]}")
