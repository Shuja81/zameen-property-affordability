"""Draws the end-to-end system architecture to docs/architecture/system_architecture.png.
Run: python pipeline/make_architecture.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parent.parent / "docs/architecture/system_architecture.png"
OUT.parent.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
INK, MUTED = "#0F172A", "#475569"
W, H = 160, 118
fig, ax = plt.subplots(figsize=(16, 11.8))
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")


def box(x, y, w, h, title, lines=(), fc="#FFFFFF", ec="#CBD5E1", tc=INK, dashed=False, ts=11.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.4", fc=fc, ec=ec, lw=1.6,
                                ls="--" if dashed else "-"))
    top = y + h - 2.6
    ax.text(x + w / 2, top, title, ha="center", va="center", fontsize=ts, fontweight="bold", color=tc)
    for i, t in enumerate(lines):
        ax.text(x + w / 2, top - 3.0 - i * 2.35, t, ha="center", va="center", fontsize=9, color=tc if tc != INK else MUTED)


def band(y, h, label, color, tint):
    ax.add_patch(FancyBboxPatch((1, y), W - 2, h, boxstyle="round,pad=0,rounding_size=2", fc=tint, ec="none"))
    ax.add_patch(FancyBboxPatch((1, y), 17, h, boxstyle="round,pad=0,rounding_size=2", fc=color, ec="none"))
    ax.text(9.5, y + h / 2, label, ha="center", va="center", fontsize=12, fontweight="bold", color="white", linespacing=1.4)


def arrow(a, b, color="#64748B", dashed=False):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=1.8, color=color,
                                 ls="--" if dashed else "-"))


ax.text(1, 115, "Pakistan Property Affordability: System Architecture", fontsize=22, fontweight="bold", color=INK)
ax.text(1, 111.3, "End to end: raw sources to stakeholder decisions.   Solid = built.   Dashed = planned.",
        fontsize=11.5, color=MUTED)

# layer 1: sources
band(92, 16, "1\nDATA\nSOURCES", "#334155", "#F1F5F9")
box(21, 94, 32, 12, "Zameen 2019 (Kaggle)", ["Property.csv, ';' separated", "191,393 rows x 17 cols"])
box(56, 94, 32, 12, "Zameen 2022 (GitHub)", ["9 linked CSVs, 29,078 houses", "about 930k nearby places"])
box(91, 94, 32, 12, "PBS CPI (monthly)", ["from State Bank table", "feeds step 11"])
box(126, 94, 31, 12, "PBS SPI (PDF)", ["43 monthly price annexes", "parse_spi.py: food cost in Page C"])

# layer 2: ingestion + cleaning
band(48, 40, "2\nPROCESSING\n(Python,\npandas)", "#1D4ED8", "#EFF6FF")
steps = [("1  Load", ["both snapshots"]), ("2  Scope", ["houses, 4 cities"]), ("3  Union", ["parse two date", "formats"]),
         ("4  Join", ["nearby places", "(2022 only)"]), ("5  De-duplicate", ["ID, then same ad"]), ("6  Units", ["all areas", "to marla"])]
steps2 = [("7  Validate", ["price > 0"]), ("8  Missing", ["agency filled,", "0 beds to null"]),
          ("9  Derive", ["price/marla,", "size band, keywords"]), ("10  Outliers", ["IQR flag per", "city/size/year"]),
          ("11  CPI adjust", ["real price in", "2022 rupees"])]
for i, (t, l) in enumerate(steps):
    x = 21 + i * 23
    box(x, 73, 20, 12, t, l, ts=10.5)
    if i: arrow((x - 3, 79), (x, 79))
for i, (t, l) in enumerate(steps2):
    x = 136 - i * 23
    box(x, 56, 20, 12, t, l, ts=10.5, )
    if i: arrow((x + 23, 62), (x + 20, 62))
arrow((146, 73), (146, 68))
ax.text(88.5, 51.5, "pipeline/clean_zameen.py : one reproducible script, row counts logged before and after every step",
        ha="center", fontsize=10, style="italic", color="#1D4ED8")
arrow((37, 94), (31, 85)); arrow((72, 94), (34, 85))


# layer 3: storage
band(32, 13, "3\nCURATED\nDATA", "#0F766E", "#F0FDFA")
box(21, 33.5, 44, 10, "zameen_clean.csv", ["104,538 rows x 34 fields"], fc="#0F766E", ec="#0F766E", tc="white")
box(68, 33.5, 42, 10, "cleaning_log.csv", ["audit trail of each step"])
box(113, 33.5, 44, 10, "dq_scorecard.csv", ["completeness and outliers"])
arrow((54, 56), (43, 43.8))

# layer 4: semantic
band(17, 12, "4\nTABLEAU\nMODEL", "#6D28D9", "#F5F3FF")
box(21, 18, 32, 10, "Data source", ["extract filter: no outliers"])
box(56, 18, 32, 10, "Calculated fields", ["real price, change, yield"])
box(91, 18, 32, 10, "Parameters", ["income, savings, loan rate"])
box(126, 18, 31, 10, "Actions", ["click a city to filter"])
arrow((37, 33.5), (37, 28.2))
for x in (53, 88, 123): arrow((x, 23), (x + 3, 23))

# layer 5: presentation
band(1, 13, "5\nDASHBOARD\n& USERS", "#BE123C", "#FFF1F2")
box(20, 2.5, 25, 10, "Home Finder", ["can we afford it?"], fc="#4F46E5", ec="#4F46E5", tc="white", ts=10.5)
box(47, 2.5, 25, 10, "A  Market Overview", ["KPIs, map, histogram"], fc="#4F46E5", ec="#4F46E5", tc="white", ts=10.5)
box(74, 2.5, 25, 10, "B  Price Drivers", ["size, schools, agencies"], fc="#4F46E5", ec="#4F46E5", tc="white", ts=10.5)
box(101, 2.5, 25, 10, "C  Affordability", ["2019 vs 2022, rent + food"], fc="#4F46E5", ec="#4F46E5", tc="white", ts=10.5)
box(129, 2.5, 28, 10, "Stakeholders", ["buyers, banks,", "agencies, planners"], ts=10.5)
arrow((72, 18), (72, 12.7))
arrow((126, 7.5), (129, 7.5))
fig.savefig(OUT, dpi=170, bbox_inches="tight", facecolor="white")
print("wrote", OUT)
