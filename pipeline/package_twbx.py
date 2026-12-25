"""Packs the workbook and its two CSV files into dashboards/Zameen_Dashboard.twbx,
so it opens on a computer that does not have this folder. Run: python pipeline/package_twbx.py
"""
import csv
import io
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
x = (ROOT / "dashboards/Zameen_Dashboard.twb").read_text(encoding="utf-8")
x = re.sub(r"directory='[^']*data/clean'", "directory='Data'", x)
x = re.sub(r"directory='[^']*data/external'", "directory='Data'", x)
out = ROOT / "dashboards/Zameen_Dashboard.twbx"
# agent names and listing links are not used by any chart, so they are blanked in the shared copy
buf = io.StringIO()
with open(ROOT / "data/clean/zameen_clean.csv", encoding="utf-8", newline="") as f:
    rows = csv.reader(f)
    head = next(rows)
    blank = [head.index(c) for c in ("agent", "page_url")]
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(head)
    for row in rows:
        for i in blank:
            row[i] = ""
        w.writerow(row)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("Zameen_Dashboard.twb", x)
    z.writestr("Data/zameen_clean.csv", buf.getvalue())
    z.write(ROOT / "data/external/essentials_basket.csv", "Data/essentials_basket.csv")
print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB")
