"""Exploratory analysis and price model. Writes charts to docs/analysis/ and numbers to
docs/analysis/results.txt.  Run: python pipeline/analysis.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/analysis"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, LIGHT = "#1F3A5F", "#9FB3CC"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlelocation": "left"})
d = pd.read_csv(ROOT / "data/clean/zameen_clean.csv", low_memory=False)
v = d[~d.is_outlier]
s = v[v.purpose == "For Sale"].copy()
report = []


def log(title, obj):
    report.append(f"== {title}\n{obj}\n")


def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=170)
    plt.close()


# 1 distribution, raw vs log
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ax[0].hist(s.price / 1e6, bins=60, color=NAVY); ax[0].set_title("Price is heavily skewed"); ax[0].set_xlabel("PKR million")
ax[1].hist(np.log10(s.price), bins=60, color=NAVY); ax[1].set_title("Log price is near normal"); ax[1].set_xlabel("log10 PKR")
save("01_price_distribution.png")
log("skew of price, log price", (round(s.price.skew(), 2), round(np.log10(s.price).skew(), 2)))

# 2 box plots by city and year
fig, ax = plt.subplots(figsize=(9, 4))
groups, labels, colors = [], [], []
for c in ["Islamabad", "Karachi", "Lahore", "Peshawar"]:
    for y in (2019, 2022):
        g = s[(s.city == c) & (s.snapshot_year == y)].price_per_marla / 1e6
        if len(g):
            groups.append(g); labels.append(f"{c}\n{y}"); colors.append(LIGHT if y == 2019 else NAVY)
b = ax.boxplot(groups, patch_artist=True, showfliers=False, medianprops={"color": "#E11D48", "lw": 2})
for p, c in zip(b["boxes"], colors):
    p.set_facecolor(c)
ax.set_xticklabels(labels); ax.set_ylabel("PKR million per marla"); ax.set_title("Spread of price per marla (red = median)")
save("02_box_city_year.png")

# 3 correlation heatmap (2022 sale)
cols = ["price", "area_marla", "price_per_marla", "bedrooms", "baths", "nearby_schools", "nearby_hospitals", "nearby_parks", "nearby_restaurants"]
cm = s[s.snapshot_year == 2022][cols].corr(method="spearman")
fig, ax = plt.subplots(figsize=(7.5, 6))
im = ax.imshow(cm, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(cols)), cols, rotation=45, ha="right"); ax.set_yticks(range(len(cols)), cols)
for i in range(len(cols)):
    for j in range(len(cols)):
        ax.text(j, i, f"{cm.iloc[i, j]:.2f}", ha="center", va="center", fontsize=8,
                color="white" if abs(cm.iloc[i, j]) > 0.55 else "black")
fig.colorbar(im, shrink=.8); ax.set_title("Spearman correlation, 2022 houses for sale")
save("03_correlation.png")
log("spearman with price", cm["price"].round(2).to_string())

# 4 listings per month
m = d.groupby("year_month").size()
fig, ax = plt.subplots(figsize=(10, 3.2)); ax.bar(range(len(m)), m.values, color=NAVY)
ax.set_xticks(range(len(m)), m.index, rotation=90, fontsize=8); ax.set_title("Listings by month added (two separate snapshots)")
save("04_listings_per_month.png")
log("listings per month", m.to_string())

# 5 monthly median price per marla
mm = s.groupby(["year_month", "city"]).price_per_marla.agg(["median", "size"])
mm = mm[mm["size"] >= 100]["median"].unstack() / 1e6
fig, ax = plt.subplots(figsize=(10, 3.6))
for c, col in zip(mm.columns, ["#1F3A5F", "#E07A1F", "#2A9D8F", "#8E44AD"]):
    ax.plot(range(len(mm)), mm[c], marker="o", label=c, color=col)
ax.set_xticks(range(len(mm)), mm.index, rotation=90, fontsize=8); ax.legend(frameon=False)
ax.set_title("Median price per marla by month (months with 100+ listings)"); ax.set_ylabel("PKR million")
save("05_monthly_median.png")

# 6 societies/locations: cheapest and dearest (2022, 100+ listings)
loc = s[s.snapshot_year == 2022].groupby(["city", "location"]).price_per_marla.agg(["median", "size"])
loc = loc[loc["size"] >= 100].sort_values("median")
pick = pd.concat([loc.head(10), loc.tail(10)])
fig, ax = plt.subplots(figsize=(8.5, 6.5))
ax.barh([f"{l}, {c}"[:45] for c, l in pick.index], pick["median"] / 1e6, color=[LIGHT] * len(loc.head(10)) + [NAVY] * len(loc.tail(10)))
ax.set_title("10 cheapest and 10 dearest areas, 2022 (100+ listings)"); ax.set_xlabel("PKR million per marla")
save("06_locations.png")
log("cheapest areas", loc.head(10).to_string()); log("dearest areas", loc.tail(10).to_string())


# 7 regression: log price
def ols(df, num, cat):
    X = [np.ones(len(df))]
    names = ["intercept"]
    for n in num:
        X.append(df[n].to_numpy(float)); names.append(n)
    for c, base in cat.items():
        for lv in sorted(df[c].unique()):
            if lv != base:
                X.append((df[c] == lv).to_numpy(float)); names.append(f"{c}={lv}")
    X = np.column_stack(X); y = np.log(df.price.to_numpy(float))
    rng = np.random.default_rng(42); idx = rng.permutation(len(df)); cut = int(len(df) * .8)
    tr, te = idx[:cut], idx[cut:]
    beta = np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    r2 = lambda i: 1 - ((y[i] - X[i] @ beta) ** 2).sum() / ((y[i] - y[i].mean()) ** 2).sum()
    return pd.Series(beta, names), r2(tr), r2(te)


a = s.dropna(subset=["bedrooms", "baths"]).copy()
a["log_area"] = np.log(a.area_marla)
steps = [("area only", ["log_area"], {}),
         ("+ city", ["log_area"], {"city": "Lahore"}),
         ("+ year", ["log_area"], {"city": "Lahore", "snapshot_year": 2019}),
         ("+ bedrooms, baths", ["log_area", "bedrooms", "baths"], {"city": "Lahore", "snapshot_year": 2019})]
r = []
for name, num, cat in steps:
    beta, tr, te = ols(a, num, cat); r.append((name, tr, te))
log("model comparison (R2 train, test)", pd.DataFrame(r, columns=["model", "train", "test"]).round(3).to_string(index=False))
log("final coefficients", beta.round(3).to_string())
b22 = a[(a.snapshot_year == 2022)].dropna(subset=["nearby_schools"])
beta22, tr22, te22 = ols(b22, ["log_area", "bedrooms", "baths", "nearby_schools", "nearby_hospitals", "nearby_parks"], {"city": "Lahore"})
log("2022 model with amenities", f"train {tr22:.3f} test {te22:.3f} n {len(b22)}\n{beta22.round(4).to_string()}")
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.barh([x[0] for x in r], [x[2] for x in r], color=NAVY); ax.invert_yaxis(); ax.set_xlim(0, 1)
for i, x in enumerate(r):
    ax.text(x[2] + .01, i, f"{x[2]:.2f}", va="center")
ax.set_title("Share of price variation explained (test R-squared)")
save("07_model_r2.png")

(OUT / "results.txt").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
