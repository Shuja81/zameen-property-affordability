"""Extra findings charts in docs/analysis/. Run after clean_zameen.py."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/analysis"
NAVY, LIGHT, RED = "#1F3A5F", "#9FB3CC", "#C0392B"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlelocation": "left"})
d = pd.read_csv(ROOT / "data/clean/zameen_clean.csv", low_memory=False)
v = d[~d.is_outlier]
s = v[v.purpose == "For Sale"]
CITIES = ["Islamabad", "Karachi", "Lahore"]


def save(n):
    plt.tight_layout(); plt.savefig(OUT / n, dpi=170); plt.close()


def grouped(t, title, ylabel, name):
    ax = t.plot.bar(figsize=(8, 3.6), color=[LIGHT, NAVY][-t.shape[1]:], rot=0)
    ax.set_title(title); ax.set_ylabel(ylabel); ax.set_xlabel(""); ax.legend(frameon=False); save(name)


grouped(s.groupby(["bedrooms", "snapshot_year"]).price.median().unstack().loc[2:7] / 1e6,
        "Median house price by number of bedrooms", "PKR million", "08_bedrooms.png")
kw = {k: s[s.snapshot_year == 2022].groupby(k).price_per_marla.median() for k in ["kw_corner", "kw_brand_new", "kw_furnished"]}
prem = pd.Series({k[3:].replace("_", " "): (m[True] / m[False] - 1) * 100 for k, m in kw.items()})
fig, ax = plt.subplots(figsize=(7, 3)); ax.bar(prem.index, prem.values, color=[NAVY if x >= 0 else RED for x in prem])
ax.axhline(0, color="black", lw=.8); ax.set_title("Premium when the advert mentions... (2022)"); ax.set_ylabel("% over other adverts"); save("09_keywords.png")
top = s[s.agency != "Individual seller"].agency.value_counts().head(10)
fig, ax = plt.subplots(figsize=(8, 3.8)); ax.barh(top.index[::-1], top.values[::-1], color=NAVY)
ax.set_title("Ten largest agencies by sale listings"); save("10_agencies.png")
rent = v[v.purpose == "For Rent"]
med = rent[(rent.snapshot_year == 2022) & (rent.size_band == "5-10 marla")].groupby("city").price.median()
incomes = [75000, 100000, 150000, 200000, 300000]
m = np.array([[med[c] / i * 100 for i in incomes] for c in CITIES])
fig, ax = plt.subplots(figsize=(8, 3)); ax.imshow(m, cmap="RdYlGn_r", vmin=10, vmax=80)
ax.set_xticks(range(len(incomes)), [f"{i // 1000}k" for i in incomes]); ax.set_yticks(range(3), CITIES)
for i in range(3):
    for j in range(len(incomes)):
        ax.text(j, i, f"{m[i, j]:.0f}%", ha="center", va="center")
ax.set_title("Rent of a 5-10 marla house as % of monthly income (2022)"); save("11_rent_income.png")
nom = s.groupby(["city", "snapshot_year"]).price_per_marla.median()
ch = pd.Series({c: nom[c, 2022] / nom[c, 2019] - 1 for c in CITIES})
ratios = {"Annual CPI, FY19 to FY22 (1.35)": 158.48 / 117.18, "Used in dashboard (1.50)": 175.71 / 117.18}
t = pd.DataFrame({k: ((1 + ch) / r - 1) * 100 for k, r in ratios.items()})
ax = t.plot.bar(figsize=(8, 3.6), color=[LIGHT, NAVY], rot=0); ax.axhline(0, color="black", lw=.8)
ax.set_title("Real price change depends on which CPI months are used"); ax.set_ylabel("% after inflation"); ax.legend(frameon=False); save("12_cpi_sensitivity.png")
print(prem.round(1).to_string()); print(t.round(1).to_string()); print(top.head(3).to_string())
print("price by bedrooms", (s.groupby(["bedrooms", "snapshot_year"]).price.median().unstack().loc[2:7] / 1e6).round(1).to_string())

# 13 monthly staple-food basket per city (PBS weekly price reports)
b = pd.read_csv(ROOT / "data/external/essentials_basket.csv")
b = b[b["items"] == 11]
b["date"] = pd.to_datetime(dict(year=b.year, month=b.month, day=1))
t = b.pivot(index="date", columns="city", values="basket_pkr").asfreq("MS")
ax = t.plot(figsize=(9, 3.8), color=["#1F3A5F", "#E07A1F", "#2A9D8F", "#8E44AD"], lw=2)
ax.set_title("Monthly cost of 11 staple foods for a family (gaps = no archived report)"); ax.set_ylabel("PKR"); ax.set_xlabel(""); ax.legend(frameon=False)
save("13_food_basket.png")
y = b.groupby(["year", "city"]).basket_pkr.median().unstack()
print(((y.loc[2022] / y.loc[2019] - 1) * 100).round(1))
