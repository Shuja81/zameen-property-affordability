# Pakistan Property Market Analysis (Zameen.com)

Data Visualization semester project. **Core question:** which Pakistani city is most affordable for a middle-class family, and how did that change between 2019 and 2022?

Tools: Python (cleaning), Tableau Desktop (dashboard). Deadline: 15 Jan 2027.

## Architecture: raw data to dashboard

```
 SOURCES (raw/, not committed)           CLEANING (pipeline/)                 TABLEAU
 ┌──────────────────────────┐
 │ Kaggle Property.csv 2019 │──┐   1 load (sep=';')
 │ 191,393 rows, 17 cols    │  │   2 scope: houses in 4 cities
 └──────────────────────────┘  │   3 harmonise schema, union years,
 ┌──────────────────────────┐  ├─▶     parse dates (2019 MM-DD-YYYY,        data/clean/zameen_clean.csv
 │ GitHub 2022 .rar, 9 CSVs │──┘       2022 M/D/YYYY)                    ─▶  ┌───────────────────────────┐
 │ 29,078 house listings    │      4 nearby places -> counts per property     │ Tableau data source       │
 │ + 930k nearby places     │      5 de-duplicate (ID, then same ad)          │  Page A Market Overview   │
 └──────────────────────────┘      6 area -> marla (kanal x20, sq yd /25)     │  Page B What Drives Price │
 ┌──────────────────────────┐      7 drop invalid prices                      │  Page C Trends/Afford.    │
 │ PBS CPI (planned)        │ ─ ─▶ 8 missing values (agency, 0 beds)          └───────────────────────────┘
 │ data/external/cpi.csv    │      9 derived fields (price/marla, size band,  dashboards/Zameen.twbx
 └──────────────────────────┘        272.25 sq ft sensitivity, keywords)
 ┌──────────────────────────┐     10 outlier flag (IQR, kept not dropped)
 │ PBS SPI PDFs (optional)  │     11 CPI join (only if cpi.csv exists)
 └──────────────────────────┘
                                   Also written: cleaning_log.csv, dq_scorecard.csv
```

## Repository layout

| Path | What it is |
|---|---|
| `pipeline/clean_zameen.py` | The whole cleaning pipeline, one script, logs rows before/after each step |
| `data/clean/cleaning_log.csv` | Step, rule, rows before, rows after |
| `data/clean/dq_scorecard.csv` | Data-quality numbers per snapshot |
| `data/clean/zameen_clean.csv` | Tableau input (git-ignored, ~39 MB; regenerate) |
| `data/external/cpi.csv` | Optional `year_month,cpi` file for real-price fields |
| `dashboards/` | Tableau workbook (.twbx) |
| `docs/` | Lab 14 report and screenshots |
| `raw/` | Downloads (git-ignored) |

## Reproduce

1. Download `Property.csv` (Kaggle, huzefakhan, Zameen.com Property Data Pakistan) and unzip to `raw/zameen2019/`.
2. Download `Zameen Data Set.rar` from GitHub `huzefakhan/Realstate-Data-set-2022-Zameen.com` and extract to `raw/zameen2022/extracted/`.
3. `pip install pandas numpy`
4. `python pipeline/clean_zameen.py`
5. In Tableau: Connect > Text file > `data/clean/zameen_clean.csv`.

## Key data decisions

- **Marla:** 225 sq ft (Zameen's definition, 25 sq yd). `price_per_marla_272` holds the 272.25 sq ft version for the sensitivity check.
- **Scope:** the 2022 release is houses only in Lahore, Karachi, Islamabad, Peshawar, so 2019 is filtered the same way. Peshawar has 103 listings in 2022 and none in 2019: treat as small sample.
- **Outliers** are flagged (`is_outlier`), not deleted. Dashboard medians exclude them.
- **Duplicates:** one row kept per same coordinates/price/area/bedrooms/agent (+description in 2022). Rule is aggressive for 2019, which has no description.
- **Known limits:** asking prices, not sale prices; two snapshots only (no forecast); few 2022 rentals (1,556).

## Dashboard pages

| Page | Visuals |
|---|---|
| A Market Overview | KPI band, map of price/marla, price by city, price histogram |
| B What Drives Price | area vs price scatter, box plot by size band, nearby amenities, agency premium |
| C Trends & Affordability | 2019 vs 2022 dumbbell, rent-to-price, affordability calculator |

## Status

See `docs/` for the Lab 14 progress report.
