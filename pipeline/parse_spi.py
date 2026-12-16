"""Extracts city prices of staple foods from the weekly SPI annex PDFs and prices a monthly
family basket per city. Output: data/external/essentials_basket.csv. Run with python -I.
"""
import site
import sys

sys.path.append(site.getusersitepackages())
import re
from pathlib import Path

import pandas as pd
import pypdf

ROOT = Path(__file__).resolve().parent.parent
# column order of the annex city tables (page 1: cities 1-7, page 2: cities 8-14)
PAGE_CITIES = [["Islamabad", "Rawalpindi", "Gujranwala", "Sialkot", "Lahore", "Faisalabad", "Sargodha"],
               ["Multan", "Bahawalpur", "Karachi", "Hyderabad", "Sukkur", "Larkana", "Peshawar"]]
# item: (description pattern, quantity a family of about six uses per month, in kg / litre / dozen)
BASKET = {
    "wheat flour": (r"Wheat Flour", 40), "rice": (r"Rice Basmati Broken", 8), "milk": (r"Milk,? Fresh", 30),
    "sugar": (r"Sugar", 6), "eggs": (r"Eggs", 4), "chicken": (r"Chicken", 6), "onions": (r"Onions", 5),
    "potatoes": (r"Potatoes", 6), "tomatoes": (r"Tomatoes", 4), "pulse masoor": (r"(Pulse Masoor|Masoor)", 2),
    "pulse gram": (r"(Pulse Gram|Gram Pulse)", 2),
}
NUM = r"(?:\d[\d,]*\.\d+|N\.?A\.?)"


def unit_qty(line):
    m = re.search(r"([\d.]+)\s*(Kg|Ltr|Gm)\b", line, re.I)
    if m:
        q = float(m.group(1))
        return q / 1000 if m.group(2).lower() == "gm" else q
    return 1.0


rows, problems = [], []
for pdf in sorted((ROOT / "raw/pbs/spi").glob("spi_*.pdf")):
    year, month = map(int, pdf.stem.split("_")[1:])
    try:
        pages = pypdf.PdfReader(pdf).pages
        for page, cities in zip(pages[:2], PAGE_CITIES):
            for line in (page.extract_text() or "").split("\n"):
                nums = re.findall(NUM, line)
                if len(nums) != 21:
                    continue
                text = line[:line.find(nums[0])]
                for item, (pat, qty) in BASKET.items():
                    if re.search(pat, text, re.I):
                        for i, city in enumerate(cities):
                            avg = nums[i * 3 + 1]
                            if city in ("Islamabad", "Karachi", "Lahore", "Peshawar") and avg[0].isdigit():
                                price = float(avg.replace(",", "")) / unit_qty(text)
                                rows.append((year, month, city, item, round(price, 2), qty))
    except Exception as e:
        problems.append(f"{pdf.name}: {e}")

d = pd.DataFrame(rows, columns=["year", "month", "city", "item", "price_per_unit", "monthly_qty"])
d = d.drop_duplicates(["year", "month", "city", "item"])
d["cost"] = d.price_per_unit * d.monthly_qty
d.to_csv(ROOT / "data/external/essentials_prices.csv", index=False)
g = d.groupby(["year", "month", "city"]).agg(basket_pkr=("cost", "sum"), items=("item", "count")).reset_index()
g.to_csv(ROOT / "data/external/essentials_basket.csv", index=False)
print("months parsed", g[["year", "month"]].drop_duplicates().shape[0], "problems", problems)
print(g.groupby(["year", "city"])[["basket_pkr", "items"]].median().round(0))
print(d.groupby("item").price_per_unit.agg(["min", "median", "max"]))
