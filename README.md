# Zameen Property Affordability

**Which Pakistani city is most affordable for a middle-class family, and how did that change between 2019 and 2022?**

A data visualization project that takes two years of Zameen.com house listings, cleans them with a Tableau Prep flow, adjusts for inflation, and presents the answers in a three-page Tableau dashboard.

![System architecture](docs/architecture/system_architecture.png)

## Contents

- [Key findings](#key-findings)
- [The problem](#the-problem)
- [Who it is for](#who-it-is-for)
- [Data sources](#data-sources)
- [Cleaning pipeline](#cleaning-pipeline)
- [Data dictionary](#data-dictionary)
- [Dashboard](#dashboard)
- [Run it yourself](#run-it-yourself)
- [Repository layout](#repository-layout)
- [Limitations](#limitations)
- [Status and roadmap](#status-and-roadmap)
- [Team](#team)

## Key findings

**Prices rose sharply in rupees; after inflation they were flat or lower.** Median asking price per marla, houses for sale, outliers excluded:

| City | 2019 | 2022 | Change in rupees | Change after inflation |
|---|---:|---:|---:|---:|
| Islamabad | 2.42M | 3.58M | +47.9% | -0.7% |
| Karachi | 2.81M | 3.54M | +25.9% | -12.7% |
| Lahore | 2.14M | 3.25M | +51.9% | 0.0% |
| Peshawar | no data | 3.30M | n/a | n/a |
| **All** | 2.29M | 3.29M | **+43.8%** | **-4.7%** |

Each advert is adjusted by the index of the month it was posted. With one average index per listing period instead, the figures are Islamabad +4.5%, Karachi -11.0%, Lahore +7.3%, so only Karachi's fall holds under both.

![CPI sensitivity](docs/analysis/12_cpi_sensitivity.png)

- **Cheapest to buy (2022):** Lahore has the lowest median price per marla. Peshawar is close, but it has only 97 sale listings.
- **Cheapest to rent (2022):** a 5-10 marla house has a median monthly rent of PKR 50,000 in Karachi, 60,000 in Lahore and 65,000 in Islamabad. On a PKR 150,000 household income that is 33%, 40% and 43% of income. Karachi and Islamabad have small rental samples (83 and 74).
- **Rent against price:** Karachi's yearly rent fell from 4.7% of the sale price to 3.0%.
- **Nearby schools:** listings with 10 or more schools nearby have a median of 3.59M per marla, against 3.17M with none. This is an association, not proof of cause.
- **Typical household (2022):** a listed home under 5 marla plus food, utilities, school and health takes 87% of a typical urban income in Karachi, 91% in Lahore and 145% in Islamabad (13 adverts). Listed rentals lean towards better-off homes.
- **Marla definition does not change the ranking:** using 272.25 sq ft instead of 225 keeps the 2022 order (Islamabad, Karachi, Peshawar, Lahore).

## Home Finder: can our family afford a home here?

The practical tool of the project. Set household income, savings and a mortgage rate, and every area shows whether a 5-10 marla house is within reach, next to what renting would cost and how long a 25% deposit takes to save.

![Home Finder](docs/screenshots/home_finder.png)

At PKR 150,000 a month, PKR 5M saved and an assumed 20% rate over 20 years, no area with 30+ listings keeps the instalment within 40% of income. The mortgage rate is an assumption, not data, which is why it is a slider.

## Analysis gallery

| | |
|---|---|
| ![Spread by city](docs/analysis/02_box_city_year.png) | ![Correlation](docs/analysis/03_correlation.png) |
| ![Monthly median](docs/analysis/05_monthly_median.png) | ![Areas](docs/analysis/06_locations.png) |
| ![Model](docs/analysis/07_model_r2.png) | ![Rent against income](docs/analysis/11_rent_income.png) |
| ![Bedrooms](docs/analysis/08_bedrooms.png) | ![Missing values](docs/analysis/audit_missing.png) |

Full write-up with 11 insights and the price model: [docs/FINDINGS.md](docs/FINDINGS.md). Slides: [docs/Zameen_Presentation.pptx](docs/Zameen_Presentation.pptx).

## The problem

Pakistani house prices are quoted per property, in different units (marla, kanal, square yard), with duplicate and mistyped listings, and in rupees that lost a lot of value between the two years. A family cannot compare cities or years directly. This project fixes each of those:

| Obstacle | What we do |
|---|---|
| Mixed area units | Convert every area to marla |
| Different house sizes | Compare price per marla |
| Duplicate adverts | De-duplicate by ID, then by identical advert details |
| Extreme values | Flag with an IQR rule, keep them, exclude from medians |
| Inflation | Restate every price in 2022 rupees using CPI |

## Who it is for

| Stakeholder | Decision it supports |
|---|---|
| Home buyers and young professionals | Which city and size fits the budget; rent or buy |
| Banks offering home loans | Realistic loan sizes per city |
| Real-estate agencies | Competitive pricing against the city median |
| City planners | Where affordable supply is lacking |

## Data sources

| Source | What it gives | Size |
|---|---|---|
| Kaggle, *Zameen.com Property Data Pakistan* (huzefakhan), `Property.csv` | 2019 snapshot (Aug 2018 to Aug 2019) | 191,393 rows, 17 columns |
| GitHub, `huzefakhan/Realstate-Data-set-2022-Zameen.com` | 2022 snapshot: 9 linked tables | 29,078 house listings, about 930k nearby places |
| Pakistan Bureau of Statistics, historical index workbook (base 2015-16) | Monthly inflation index | `data/external/cpi.csv` |
| Pakistan Bureau of Statistics, household survey (HIES) 2018-19 and 2024-25 | Income, utility, school and health spending | `data/external/household.csv` |

**How the CPI was applied.** Every listing month uses the published monthly national index; there are no estimated months.

## Cleaning pipeline

The Tableau Prep flow `prep/zameen_cleaning.tfl` writes `data/clean/zameen_clean.csv`. `pipeline/clean_zameen.py` repeats the same steps as a cross-check and logs the row count of each step to `data/clean/cleaning_log.csv`.

| Step | Rule | Rows after |
|---|---|---:|
| 1 Load | 2019 is `;` separated; 2022 is comma separated | 191,393 and 29,078 |
| 2 Scope | 2019 filtered to houses in the four 2022 cities | 95,962 |
| 3 Union | Harmonise columns, parse MM-DD-YYYY and M/D/YYYY dates | 125,040 |
| 4 Nearby places | Count schools, hospitals, parks, restaurants (2022 only) | 125,040 |
| 5a Duplicate IDs | One per ID within a snapshot | 125,040 |
| 5b Duplicate adverts | Same location, price, area, bedrooms, purpose, agent (and description) | 104,548 |
| 6 Units | 1 kanal = 20 marla; 25 sq yd = 1 marla (225 sq ft) | 104,538 |
| 7 Price check | Price must be above zero | 104,538 |
| 8 Missing values | Blank agency becomes "Individual seller"; 0 bedrooms or baths become empty | 104,538 |
| 8b Agency names | An e-mail address typed as an agency becomes "Unnamed agency"; three spellings of Syed Brothers are merged | 104,538 |
| 9 Derived fields | Price per marla, size band, dates, keyword flags | 104,538 |
| 10 Outliers | IQR x 1.5 per city, purpose, size band and year (flagged, not deleted) | 104,538 |
| 11 Inflation | Real price in 2022 rupees | 104,538 |

**Data-quality scorecard**

| Snapshot | Raw rows | Clean rows | Individual sellers | Bedrooms missing | Outliers |
|---|---:|---:|---:|---:|---:|
| 2019 | 191,393 | 75,995 | 26.2% | 8.7% | 3.5% |
| 2022 | 29,078 | 28,543 | 38.0% | 5.3% | 3.0% |

## Data dictionary

| Field | Type | Meaning |
|---|---|---|
| `property_id` | identifier | Zameen listing ID |
| `snapshot_year` | ordinal | 2019 or 2022 |
| `date`, `year`, `month`, `quarter` | temporal | Date the advert was added |
| `province`, `city`, `location` | categorical, spatial | Where the house is |
| `latitude`, `longitude` | spatial | Map position |
| `purpose` | categorical | For Sale or For Rent |
| `price` | quantitative | Asking price or monthly rent, PKR |
| `area_marla` | quantitative | Area in 225 sq ft marla |
| `price_per_marla`, `price_per_marla_real` | quantitative | Nominal and in 2022 rupees |
| `price_per_marla_272` | quantitative | Sensitivity check with a 272.25 sq ft marla |
| `size_band` | ordinal | Under 5, 5-10, 10-20 marla, 1 kanal+ |
| `bedrooms`, `baths` | ordinal | Empty when not stated |
| `agency`, `agent` | categorical | Seller |
| `nearby_schools`, `nearby_hospitals`, `nearby_parks`, `nearby_restaurants` | quantitative | 2022 only |
| `kw_corner`, `kw_brand_new`, `kw_furnished` | boolean | Found in the description |
| `is_outlier` | boolean | Outside the IQR range for its group |

## Dashboard

The workbook is `dashboards/Zameen_Dashboard.twb`.

| Page | View | Question it answers | Why this chart |
|---|---|---|---|
| A Market Overview | KPI tiles | What is the headline? | A single number is read fastest |
| A | City map | Where is it expensive? | Position shows geography |
| A | Price by city and year | Which city rose most? | Bars compare on a common scale |
| A | Price histogram | What do most houses cost? | Shows the shape of the distribution |
| B What Drives Price | Median price at each house size, one line per city | How does size move price? | Lines show the trend without thousands of overlapping dots |
| B | Price per marla by size | Are small houses cheaper per marla? | Grouped bars |
| B | Price by schools nearby | Do amenities matter? | Ordered groups |
| B | Agency premium | Which large agencies list above the median? | Diverging from zero |
| C Affordability | Nominal and real price | Did prices truly rise? | One bar pair per city from a shared zero line |
| C | Rent as % of price | Where is renting cheap compared with buying? | Bars by city and year |
| C | Rent as % of income | Can my household afford it? | Driven by an income parameter |

**Interactivity:** budget parameter (PKR 1-10M per marla), monthly income parameter (PKR 50k-600k), and click-to-filter on city charts.

**Page A**:

![Page A](docs/screenshots/dashboard_page_a.png)

**Page B: what drives price**

![Page B](docs/screenshots/page_b.png)

**Page C: affordability**

![Page C](docs/screenshots/page_c.png)

Rent plus staple food takes about 52% of a PKR 150,000 income in Islamabad, 48% in Lahore and 43% in Karachi (2022, 5-10 marla). Among these three, Karachi is the cheapest to rent and eat in. Peshawar has no rental listings, so it cannot be compared.

From 2019 to 2022 the monthly cost of rent plus food rose 32% to 36%, against general price rises of about 50%. If pay rose 50%, the share of income fell (59% to 52% in Islamabad, 48% to 43% in Karachi, 52% to 48% in Lahore). If pay did not rise at all, it rose instead (39% to 52%, 32% to 43%, 35% to 48%). Pay is not in the data, so the dashboard has a slider for it.

![Food cost trend](docs/screenshots/food_trend.png)

**Page D: areas and condition.** Same-size comparison across cities, the premium for new houses, and a ranking of every area with 50+ sale listings in 2022.

![Page D](docs/screenshots/page_d.png)

**Drill-down (Page A):** point at the City heading and press + to open each city's areas.

![City to area](docs/screenshots/drill_down.png)

## Deploy and share

1. Build the packaged workbook, which carries its own data: `python pipeline/package_twbx.py`
2. Open `dashboards/Zameen_Dashboard.twbx` in Tableau Desktop or Tableau Reader.
3. To put it online, sign in to Tableau Public from Tableau and use Server > Tableau Public > Save to Tableau Public As. Anything published there is visible to everyone.

## Run it yourself

**Needs:** Python 3.10+, `pandas`, `numpy`, `matplotlib`, and Tableau Desktop.

1. Download `Property.csv` from the Kaggle dataset into `raw/zameen2019/`.
2. Download `Zameen Data Set.rar` from the GitHub dataset and extract it into `raw/zameen2022/extracted/`.
3. Run:

```bash
pip install pandas numpy matplotlib
pip install openpyxl xlrd
python pipeline/parse_cpi.py           # inflation index from the PBS workbook
python pipeline/parse_hies.py          # typical household figures from the survey tables
python pipeline/audit.py               # profiles the raw files
python pipeline/clean_zameen.py        # cross-check and cleaning log
tableau-prep-cli.bat -t prep/zameen_cleaning.tfl   # builds data/clean/zameen_clean.csv
python tests/test_data.py              # 8 data-quality checks
python pipeline/analysis.py            # charts and price model
python pipeline/eda_deep.py
```

4. Open `dashboards/Zameen_Dashboard.twb` in Tableau. If it cannot find the data, point it at your copy of `data/clean/zameen_clean.csv`.

## Repository layout

| Path | Contents |
|---|---|
| `pipeline/clean_zameen.py` | Cleaning pipeline |
| `pipeline/audit.py`, `analysis.py` | Raw audit, analysis, model, charts |
| `tests/test_data.py` | Data-quality tests |
| `data/clean/` | Cleaning log and quality scorecard (the large CSV is regenerated) |
| `data/external/cpi.csv`, `household.csv` | Inflation index, household survey figures |
| `pipeline/parse_cpi.py`, `parse_hies.py` | Build those two files |
| `dashboards/` | Tableau workbook |
| `docs/` | Diagram and screenshots |

## Limitations

- Prices are **asking** prices, not sale prices.
- Two snapshots only, so there is no forecast.
- The 2022 data is houses only, so 2019 is limited to houses too.
- Peshawar has 97 sale listings in 2022 and none in 2019.
- 2022 has few rentals (1,556 rows), especially in Islamabad and Karachi.
- Household income and spending are by province, not city (Islamabad uses urban Punjab), and the 2022 values are estimates between two survey rounds.
- The Islamabad 2022 small-home rent rests on 13 adverts.
- The 2019 data has no descriptions, so its duplicate rule is stricter than for 2022.
- **The daily-essentials half covers 11 staple foods only.** Prices come from 43 monthly PBS weekly-price annexes (Internet Archive copies). The quantities for a family of about six are our assumption, and transport, water, phone and clothing are not counted.

## Status and roadmap

| Item | Status |
|---|---|
| Data collection and cleaning | Done |
| Inflation adjustment | Done (monthly index) |
| Exploratory analysis, model, insights, slides | Done |
| Page A and the Home Finder page | Done |
| Pages B, C and D | Done |
| Essentials basket from PBS weekly price reports | Done: in Page C |
| Typical household budget from the PBS household survey | Done: in Page C |
| Packaged `.twbx` and final report | Done (submitted directly, not stored in git) |

## Team

| Name | CMS ID |
|---|---|
| Shuja Naveed | 502379 |
| Amna Imran | 516513 |
| Sumeira Bibi | 514592 |

Data Visualization (Section A), NUST School of Electrical Engineering and Computer Science.
