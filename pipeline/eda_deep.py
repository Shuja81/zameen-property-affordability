"""Second round of exploratory analysis: how far can the headline findings be trusted?

1. Sampling uncertainty (bootstrap) of the real price change per city.
2. Like-for-like change: same area and same size band in both years.
3. Change in the mix of areas advertised.
4. Price of a 5-10 marla house in years of a typical urban household income.

Run: python pipeline/eda_deep.py   Writes docs/analysis/13..15 and eda_deep.txt
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/analysis"
NAVY, LIGHT = "#1F3A5F", "#9FB3CC"
CITIES = ["Islamabad", "Karachi", "Lahore"]  # Peshawar has no 2019 listings
MIN_ADS = 20
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlelocation": "left"})

d = pd.read_csv(ROOT / "data/clean/zameen_clean.csv", low_memory=False)
s = d[~d.is_outlier & (d.purpose == "For Sale")]
income = pd.read_csv(ROOT / "data/external/household.csv").set_index(["city", "year"]).income
out = []


def log(title, obj):
    out.append(f"== {title}\n{obj}\n")


def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=170)
    plt.close()


# 1 bootstrap interval for the real change in the median price per marla
rng = np.random.default_rng(42)
rows = []
for c in CITIES:
    a, b = [s[(s.city == c) & (s.snapshot_year == y)].price_per_marla_real.to_numpy() for y in (2019, 2022)]
    boot = [(np.median(rng.choice(b, len(b))) / np.median(rng.choice(a, len(a))) - 1) * 100 for _ in range(2000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    rows.append((c, (np.median(b) / np.median(a) - 1) * 100, lo, hi))
ci = pd.DataFrame(rows, columns=["city", "change", "low", "high"]).set_index("city")
log("real change % with 95% bootstrap interval", ci.round(1).to_string())
fig, ax = plt.subplots(figsize=(8, 2.8))
for i, (c, r) in enumerate(ci.iterrows()):
    ax.plot([r.low, r.high], [i, i], color=NAVY, lw=3)
    ax.plot(r.change, i, "o", color=NAVY, ms=8)
    ax.text(r.high + .6, i, f"{r.change:+.1f}%", va="center")
ax.axvline(0, color="#888", lw=1, ls="--")
ax.set_yticks(range(len(ci)), ci.index); ax.invert_yaxis(); ax.set_xlim(-17, 10)
ax.set_xlabel("change in real price per marla, 2019 to 2022 (%)")
ax.set_title("Only Karachi's fall is clear of zero (95% intervals)")
save("13_real_change_interval.png")

# 2 like for like: same area and size band, at least MIN_ADS adverts in both years
k = s.groupby(["city", "location", "size_band", "snapshot_year"]).price_per_marla_real.agg(["median", "size"]).unstack()
k = k[(k["size"][2019] >= MIN_ADS) & (k["size"][2022] >= MIN_ADS)]
ch = (k["median"][2022] / k["median"][2019] - 1) * 100
like = ch.groupby(level=0).agg(groups="size", median="median", share_fell=lambda x: (x < 0).mean() * 100)
log(f"like for like, {MIN_ADS}+ ads each year", like.round(1).to_string()
    + f"\nall: {len(ch)} groups, median {ch.median():.1f}%, {(ch < 0).mean() * 100:.0f}% fell")
fig, ax = plt.subplots(figsize=(8, 3.2))
bins = np.arange(-50, 55, 5)
ax.hist([np.clip(ch.loc[c], -50, 49) for c in ["Karachi", "Lahore"]], bins=bins, stacked=True,
        color=[NAVY, LIGHT], label=["Karachi", "Lahore"], edgecolor="white")
ax.axvline(0, color="#E11D48", lw=1.5)
ax.set_xlabel("real change in median price per marla, same area and size (%)"); ax.set_ylabel("area-size groups")
ax.set_title("Same areas, same sizes: Karachi mostly fell, Lahore split"); ax.legend(frameon=False)
save("14_like_for_like.png")

# 3 mix of areas advertised (5-10 marla)
m = s[s.size_band == "5-10 marla"]
share = m[m.location == "Bahria Town Karachi"].groupby("snapshot_year").size() / m[m.city == "Karachi"].groupby("snapshot_year").size()
log("Bahria Town share of Karachi 5-10 marla ads (%)", (share * 100).round(0).to_string())

# 4 years of typical income needed to buy a 5-10 marla house, raw and like for like
price = m.groupby(["city", "snapshot_year"]).price.median()
p = m.groupby(["city", "location", "snapshot_year"]).price.agg(["median", "size"]).unstack()
p = p[(p["size"][2019] >= MIN_ADS) & (p["size"][2022] >= MIN_ADS)]
ratio = (p["median"][2022] / p["median"][2019]).groupby(level=0).agg(["median", "size"])
rows = []
for c in CITIES:
    y19 = price[c, 2019] / (12 * income[c, 2019])
    y22 = price[c, 2022] / (12 * income[c, 2022])
    same = y19 * ratio.loc[c, "median"] / (income[c, 2022] / income[c, 2019]) if ratio.loc[c, "size"] >= 10 else np.nan
    rows.append((c, y19, y22, same, int(ratio.loc[c, "size"])))
t = pd.DataFrame(rows, columns=["city", "2019", "2022 all ads", "2022 same areas", "areas"]).set_index("city")
log("years of typical household income to buy a 5-10 marla house", t.round(1).to_string())
fig, ax = plt.subplots(figsize=(8, 3.6))
x = np.arange(len(t))
for j, (col, colour) in enumerate(zip(["2019", "2022 all ads", "2022 same areas"], ["#C9D3E1", LIGHT, NAVY])):
    bars = ax.bar(x + (j - 1) * .27, t[col], .26, color=colour, label=col)
    ax.bar_label(bars, labels=["" if np.isnan(v) else f"{v:.0f}" for v in t[col]], padding=2)
ax.set_xticks(x, t.index); ax.set_ylabel("years of income"); ax.set_ylim(0, 48)
ax.set_title("A 5-10 marla house costs 24 to 39 years of typical income")
ax.legend(frameon=False, ncol=3, loc="upper left")
save("15_price_to_income.png")

(OUT / "eda_deep.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
