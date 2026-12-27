"""Recomputes the numbers quoted in the report and slides from the data.

Run: python tests/check_claims.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/clean/zameen_clean.csv", low_memory=False)
d = d[~d.is_outlier.astype(bool)]
sale, rent = d[d.purpose == "For Sale"], d[d.purpose == "For Rent"]
s22 = sale[sale.snapshot_year == 2022]
food = pd.read_csv(ROOT / "data/external/essentials_basket.csv")
food = food[food["items"] == 11].groupby(["year", "city"]).basket_pkr.median()
home = pd.read_csv(ROOT / "data/external/household.csv").set_index(["city", "year"])
THREE = ["Islamabad", "Karachi", "Lahore"]
failed = []


def claim(text, got, expected, tol=0.5):
    ok = abs(got - expected) <= tol
    print(f"{'OK  ' if ok else 'FAIL'} {text}: {got:,.2f} (quoted {expected:,})")
    if not ok:
        failed.append(text)


def change(frame, col="price_per_marla"):
    m = frame.groupby("snapshot_year")[col].median()
    return (m[2022] / m[2019] - 1) * 100


claim("2022 median per marla, PKR M", s22.price_per_marla.median() / 1e6, 3.29, 0.01)
claim("2022 houses for sale", len(s22), 26223, 0)
claim("price change as listed, %", change(sale), 43.8, 0.1)
claim("price change after inflation, %", change(sale, "price_per_marla_real"), -4.7, 0.1)
for city, listed, real in [("Islamabad", 47.9, -0.7), ("Karachi", 25.9, -12.7), ("Lahore", 51.9, 0.0)]:
    claim(f"{city} change as listed, %", change(sale[sale.city == city]), listed, 0.1)
    claim(f"{city} change after inflation, %", change(sale[sale.city == city], "price_per_marla_real"), real, 0.1)
claim("2022 ads within PKR 3M per marla, %", (s22.price_per_marla <= 3e6).mean() * 100, 40.3, 0.1)

five = d[(d.snapshot_year == 2022) & (d.size_band == "5-10 marla")]
r5 = five[five.purpose == "For Rent"].groupby("city").price.median()
for city, rupees, share in [("Islamabad", 65000, 52), ("Karachi", 50000, 43), ("Lahore", 60000, 48)]:
    claim(f"{city} 5-10 marla rent", r5[city], rupees, 1)
    claim(f"{city} rent and food, % of 150,000", (r5[city] + food[2022, city]) / 150000 * 100, share)

for city, rise in [("Islamabad", 46), ("Karachi", 66), ("Lahore", 53)]:
    claim(f"{city} food basket rise, %", (food[2022, city] / food[2019, city] - 1) * 100, rise, 1)

small = rent[rent.size_band == "Under 5 marla"].groupby(["city", "snapshot_year"]).price
for city, year, share in [("Islamabad", 2019, 157), ("Islamabad", 2022, 145), ("Karachi", 2019, 134),
                          ("Karachi", 2022, 87), ("Lahore", 2019, 93), ("Lahore", 2022, 91)]:
    h = home.loc[(city, year)]
    total = small.median()[city, year] + food[year, city] + h.utilities + h.school_health
    claim(f"{city} {year} typical budget, % of income", total / h.income * 100, share)
claim("Islamabad 2022 small-home rent ads", small.size()["Islamabad", 2022], 13, 0)

same = five[five.purpose == "For Sale"].groupby("city").price_per_marla.median()
claim("Karachi 5-10 marla per marla, PKR M", same["Karachi"] / 1e6, 3.39, 0.01)
claim("Lahore 5-10 marla per marla, PKR M", same["Lahore"] / 1e6, 3.30, 0.01)

premium = s22.groupby(["city", "kw_brand_new"]).price_per_marla.median().unstack()
premium = (premium[True] / premium[False] - 1) * 100
claim("lowest brand-new premium, %", premium.min(), 13, 1)
claim("highest brand-new premium, %", premium.max(), 31, 1)

schools = s22.price_per_marla
claim("median with 10+ schools, PKR M", schools[s22.nearby_schools >= 10].median() / 1e6, 3.59, 0.01)
claim("median with no schools, PKR M", schools[s22.nearby_schools == 0].median() / 1e6, 3.17, 0.01)

areas = sale[sale.snapshot_year == 2022].groupby(["city", "location"]).price_per_marla.agg(["median", "size"])
areas = areas[areas["size"] >= 50]
claim("areas with 50+ sale ads in 2022", len(areas), 80, 0)
claim("dearest area / cheapest area", areas["median"].max() / areas["median"].min(), 3.5, 0.05)
claim("2022 ads between PKR 1.5M and 4M per marla, %", s22.price_per_marla.between(1.5e6, 4e6, inclusive="left").mean() * 100, 72, 1)

# like for like and price to income (report section 7.6)
k = sale.groupby(["city", "location", "size_band", "snapshot_year"]).price_per_marla_real.agg(["median", "size"]).unstack()
k = k[(k["size"][2019] >= 20) & (k["size"][2022] >= 20)]
ch = (k["median"][2022] / k["median"][2019] - 1) * 100
claim("Karachi matched groups", len(ch.loc["Karachi"]), 47, 0)
claim("Karachi matched groups that fell, %", (ch.loc["Karachi"] < 0).mean() * 100, 87, 1)
claim("Karachi matched median change, %", ch.loc["Karachi"].median(), -14, 0.5)
pay = pd.read_csv(ROOT / "data/external/household.csv").set_index(["city", "year"]).income
mid = sale[sale.size_band == "5-10 marla"].groupby(["city", "snapshot_year"]).price.median()
for c, y, v in [("Karachi", 2019, 32), ("Karachi", 2022, 39), ("Lahore", 2022, 24)]:
    claim(f"{c} {y} years of income for 5-10 marla", mid[c, y] / (12 * pay[c, y]), v, 0.5)

print(f"\n{len(failed)} claim(s) did not match" if failed else "\nAll claims match the data")
raise SystemExit(1 if failed else 0)
