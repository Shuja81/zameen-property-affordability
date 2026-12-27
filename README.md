# Pakistan Property Affordability

**Which Pakistani city is most affordable for a middle-class family once housing and daily food are counted, and how did that change between 2019 and 2022?**

Semester project for CS 366 Data Visualization (Section A, Fall 2026), NUST School of Electrical Engineering and Computer Science.

| Name | CMS ID |
|---|---|
| Shuja Naveed | 502379 |
| Amna Imran | 516513 |
| Sumeira Bibi | 514592 |

## At a glance

| | |
|---|---|
| Listings after cleaning | 104,538 houses (75,995 from 2019, 28,543 from 2022) |
| Cities | Islamabad, Karachi, Lahore, Peshawar |
| Sources combined | Zameen.com listings (two years), nearby places, PBS inflation index, weekly food prices and household survey |
| Cleaning | Tableau Prep Builder |
| Dashboard | Tableau, five linked pages |
| Main result | Sale price per marla rose 43.8% in rupees but **fell 4.7% after inflation** |

![System architecture](docs/architecture/system_architecture.png)

## Contents

- [Where to find each deliverable](#where-to-find-each-deliverable)
- [Key findings](#key-findings)
- [How far the findings can be trusted](#how-far-the-findings-can-be-trusted)
- [The problem and who it is for](#the-problem-and-who-it-is-for)
- [Tasks the dashboard supports](#tasks-the-dashboard-supports)
- [Data](#data)
- [Cleaning in Tableau Prep](#cleaning-in-tableau-prep)
- [Exploratory analysis](#exploratory-analysis)
- [Dashboard](#dashboard)
- [Reproducing the work](#reproducing-the-work)
- [Limitations](#limitations)

## Where to find each deliverable

| Deliverable | Location |
|---|---|
| Tableau workbook | [dashboards/Zameen_Dashboard.twb](dashboards/Zameen_Dashboard.twb) |
| Tableau Prep flow | [prep/zameen_cleaning.tfl](prep/zameen_cleaning.tfl) |
| Presentation slides | [docs/Zameen_Presentation_PPT.pptx](docs/Zameen_Presentation_PPT.pptx) |
| Insights and price model | [docs/FINDINGS.md](docs/FINDINGS.md) |
| Detailed report | Submitted separately |

## Key findings

Median asking price per marla, houses for sale, outliers excluded:

| City | 2019 | 2022 | Change in rupees | Change after inflation |
|---|---:|---:|---:|---:|
| Islamabad | 2.42M | 3.58M | +47.9% | -0.7% |
| Karachi | 2.81M | 3.54M | +25.9% | -12.7% |
| Lahore | 2.14M | 3.25M | +51.9% | 0.0% |
| Peshawar | no data | 3.30M | n/a | n/a |
| **All** | 2.29M | 3.29M | **+43.8%** | **-4.7%** |

- **Buying:** Lahore has the lowest 2022 median price per marla. A 5-10 marla house costs about 24 years of typical urban household income in Lahore, 33 in Islamabad and 39 in Karachi.
- **Renting:** the median monthly rent for a 5-10 marla house in 2022 was PKR 50,000 in Karachi, 60,000 in Lahore and 65,000 in Islamabad.
- **Rent plus food:** on PKR 150,000 a month this takes 43% of income in Karachi, 48% in Lahore and 52% in Islamabad. Of these three, Karachi is the cheapest for a renting family.
- **Typical household:** a listed home under 5 marla plus food, utilities, school and health takes 87% of a typical urban income in Karachi, 91% in Lahore and 145% in Islamabad.
- **Location:** among areas with 50 or more sale listings, the dearest costs 3.5 times as much per marla as the cheapest.
- **Size:** area alone explains 74% of the variation in price.

## How far the findings can be trusted

We tested our own headline results instead of reporting medians alone.

| Test | Result |
|---|---|
| 95% bootstrap interval for the real price change | Karachi's fall holds (11% to 14%). Lahore is flat. Islamabad is too uncertain to call (-7% to +6%) |
| Same area and size in both years | Median real change -4.0% over 176 groups; in Karachi 87% of groups fell |
| Change in which homes were listed | Bahria Town fell from 51% to 20% of Karachi's 5-10 marla adverts, which raises the city's years of income from about 29 to 39 |
| A yearly inflation average in place of monthly values | Only Karachi's fall holds under both methods |

![Real price change with intervals](docs/analysis/13_real_change_interval.png)

## The problem and who it is for

House prices in Pakistan cannot be compared as published. Areas are given in marla, kanal or square yards, adverts are repeated or mistyped, and the rupee lost much of its value between the two years.

| Obstacle | How it is handled |
|---|---|
| Mixed area units | Every area converted to marla |
| Different house sizes | Price per marla compared |
| Repeated adverts | Removed by ID, then by identical advert details |
| Extreme values | Flagged with an IQR rule, kept in the data, excluded from medians |
| Inflation | Every price restated in 2022 rupees with the monthly CPI |

| Stakeholder | Decision supported |
|---|---|
| Home buyers and young professionals | Which city, area and size fits the budget; whether to rent or buy |
| Banks offering home loans | Realistic loan sizes for each city |
| Real-estate agencies | Pricing against the city median |
| City planners | Where affordable homes are lacking |

## Tasks the dashboard supports

| Task | Abstraction | Example question |
|---|---|---|
| Compare | Compare a value across categories | Which city is cheapest per marla? |
| Trend | Compare change between two points in time | Did prices rise after inflation? |
| Distribution | Summarise the spread of a quantity | What do most houses cost? |
| Relationship | Find how two attributes move together | How does price change with size? |
| Locate and rank | Find items that meet a condition | Which areas can this household afford? |

## Data

| Source | Content | Size |
|---|---|---|
| Kaggle, *Zameen.com Property Data Pakistan* (huzefakhan) | 2019 listings (Aug 2018 to Aug 2019) | 191,393 rows, 17 columns |
| GitHub, `huzefakhan/Realstate-Data-set-2022-Zameen.com` | 2022 listings and nearby places, in linked tables | 29,078 house listings, about 930,000 nearby places |
| Pakistan Bureau of Statistics (PBS), historical price index | Monthly national CPI, base 2015-16 | [cpi.csv](data/external/cpi.csv) |
| PBS, weekly price reports | City prices of 11 staple foods | [essentials_prices.csv](data/external/essentials_prices.csv) |
| PBS, household survey (HIES) 2018-19 and 2024-25 | Income, utility, school and health spending | [household.csv](data/external/household.csv) |

The addresses of the downloaded PBS files are listed in [pbs_sources.csv](data/external/pbs_sources.csv).

**Main attributes**

| Attribute | Type | Meaning |
|---|---|---|
| `property_id` | identifier | Zameen listing ID |
| `snapshot_year` | ordinal | 2019 or 2022 |
| `date`, `year`, `month`, `quarter` | temporal | When the advert was added |
| `province`, `city`, `location` | categorical, spatial | Where the house is |
| `latitude`, `longitude` | spatial | Map position |
| `purpose` | categorical | For Sale or For Rent |
| `price` | quantitative | Asking price or monthly rent, PKR |
| `area_marla` | quantitative | Area in 225 sq ft marla |
| `price_per_marla`, `price_per_marla_real` | quantitative | As listed, and in 2022 rupees |
| `size_band` | ordinal | Under 5, 5-10, 10-20 marla, 1 kanal+ |
| `bedrooms`, `baths` | ordinal | Empty when not stated |
| `agency`, `agent` | categorical | Seller |
| `nearby_schools`, `nearby_hospitals`, `nearby_parks`, `nearby_restaurants` | quantitative | 2022 only |
| `kw_corner`, `kw_brand_new`, `kw_furnished` | boolean | Words found in the description |
| `is_outlier` | boolean | Outside the IQR range of its group |

## Cleaning in Tableau Prep

The flow [prep/zameen_cleaning.tfl](prep/zameen_cleaning.tfl) reads the raw files and writes the table the dashboard uses. Each cleaning task is a named step.

![Tableau Prep flow](docs/screenshots/prep_flow.png)

| Step | Rule | Rows after |
|---|---|---:|
| 1 Load | 2019 is `;` separated, 2022 is comma separated | 191,393 and 29,078 |
| 2 Scope | 2019 limited to houses in the four cities | 95,962 |
| 3 Union | Columns matched and two date formats parsed | 125,040 |
| 4 Nearby places | Schools, hospitals, parks and restaurants counted (2022) | 125,040 |
| 5 Duplicates | One advert per ID, then one per identical advert | 104,548 |
| 6 Units | 1 kanal = 20 marla; 25 sq yd = 1 marla | 104,538 |
| 7 Valid price | Price above zero | 104,538 |
| 8 Missing values | Blank agency becomes "Individual seller"; 0 bedrooms or baths become empty; agency spellings merged | 104,538 |
| 9 Derived fields | Price per marla, size band, dates, keyword flags | 104,538 |
| 10 Outliers | IQR x 1.5 by city, purpose, size and year (flagged, not deleted) | 104,538 |
| 11 Inflation | Real price in 2022 rupees | 104,538 |

| Snapshot | Raw rows | Clean rows | Individual sellers | Bedrooms missing | Outliers |
|---|---:|---:|---:|---:|---:|
| 2019 | 191,393 | 75,995 | 26.2% | 8.7% | 3.5% |
| 2022 | 29,078 | 28,543 | 38.0% | 5.3% | 3.0% |

**Checks on the output.** A separate Python script, `pipeline/clean_zameen.py`, repeats the cleaning and gives the same row counts for each year and the same city medians. `tests/test_data.py` runs 8 data-quality tests, and `tests/check_claims.py` recomputes the quoted figures from the data.

## Exploratory analysis

| | |
|---|---|
| **Distribution** ![Price distribution](docs/analysis/01_price_distribution.png) | **Category comparison** ![Spread by city](docs/analysis/02_box_city_year.png) |
| **Relationships** ![Correlation](docs/analysis/03_correlation.png) | **Time series** ![Monthly median](docs/analysis/05_monthly_median.png) |
| **Areas** ![Areas](docs/analysis/06_locations.png) | **Price model** ![Model](docs/analysis/07_model_r2.png) |
| **Same area and size** ![Matched groups](docs/analysis/14_like_for_like.png) | **Price against income** ![Years of income](docs/analysis/15_price_to_income.png) |

The geographic view is the city map on Page A of the dashboard. The full set of findings, with evidence, likely cause and implication, are in [docs/FINDINGS.md](docs/FINDINGS.md).

## Dashboard

Five pages: an overview, three analysis pages and a tool for a household's own figures.

| Page | Views | Question answered |
|---|---|---|
| A Market Overview | KPI tiles, city map, price by city and year, price histogram | Where is it expensive, and what do most houses cost? |
| B What Drives Price | Price by size, price per marla by size, schools nearby, agency premium | What moves the price? |
| C Affordability | Real against nominal price, rent against price and income, food cost, typical household budget | Can a household afford it? |
| D Areas and Condition | Same-size comparison, premium for new houses, area ranking | Which area gives the best value? |
| Home Finder | Every area tested against income, savings and mortgage rate | Can our family afford a home here? |

**Interaction:** sliders for budget per marla, monthly income, savings and mortgage rate; click-to-filter on the city charts; drill-down from city to area.

**Page A: market overview**

![Page A](docs/screenshots/dashboard_page_a.png)

**Page B: what drives price**

![Page B](docs/screenshots/page_b.png)

**Page C: affordability**

![Page C](docs/screenshots/page_c.png)

**Page D: areas and condition**

![Page D](docs/screenshots/page_d.png)

**Home Finder**

![Home Finder](docs/screenshots/home_finder.png)

At PKR 150,000 a month, PKR 5M saved and an assumed 20% rate over 20 years, no area with 30 or more listings keeps the instalment within 40% of income. The rate is an assumption, which is why it is a slider.

**Drill-down:** on Page A, point at the City heading and press + to open each city's areas.

![City to area](docs/screenshots/drill_down.png)

## Reproducing the work

**To view the dashboard,** build the packaged workbook, which carries its own data, and open it in Tableau Desktop or Tableau Reader. This needs the clean table, so run the steps below first.

```bash
python pipeline/package_twbx.py     # writes dashboards/Zameen_Dashboard.twbx
```

**To rebuild the data** you need Python 3.10+, Tableau Prep Builder and Tableau Desktop.

1. Put `Property.csv` from the Kaggle dataset in `raw/zameen2019/`.
2. Extract `Zameen Data Set.rar` from the GitHub dataset into `raw/zameen2022/extracted/`.
3. Run:

```bash
pip install pandas numpy matplotlib
tableau-prep-cli.bat -t prep/zameen_cleaning.tfl   # writes data/clean/zameen_clean.csv
python pipeline/clean_zameen.py     # cross-check and cleaning log
python tests/test_data.py           # data-quality tests
python tests/check_claims.py        # quoted figures
python pipeline/analysis.py         # charts and price model
python pipeline/eda_deep.py         # tests of the findings
```

The inflation, food and household files are already in `data/external/`. To rebuild them, install `openpyxl`, `xlrd` and `pypdf`, then use `pipeline/fetch_pbs.py` and the `parse_*.py` scripts.

| Folder | Contents |
|---|---|
| `prep/` | Tableau Prep cleaning flow |
| `dashboards/` | Tableau workbook |
| `pipeline/` | Data collection, cross-check and analysis scripts |
| `tests/` | Data-quality and figure checks |
| `data/` | Inflation, food and household data; cleaning log |
| `docs/` | Slides, findings, charts and screenshots |

The raw downloads and the large clean table are not stored in the repository.

## Limitations

- Prices are **asking** prices, not sale prices.
- There are only two snapshots, so nothing is forecast.
- The 2022 data has houses only, so 2019 is limited to houses too.
- Peshawar has 97 sale listings in 2022, none in 2019 and no rentals, so it cannot be compared over time or on rent.
- Rentals are few in 2022 (1,556 rows), especially in Islamabad and Karachi. The Islamabad small-home rent rests on 13 adverts.
- Household income and spending are by province, not city (Islamabad uses urban Punjab), and the 2022 values are estimates between two survey rounds.
- The daily-essentials basket covers 11 staple foods for a family of about six. The quantities are our assumption, and transport, water, phone and clothing are not counted.
- The 2019 data has no descriptions, so its duplicate rule is stricter than the 2022 one.
