# Findings

All figures are median asking prices for houses, outliers excluded. Each insight gives what we saw, the evidence, a likely cause (our interpretation, not proven) and what to do with it.

| # | Type | Observation | Evidence | Likely cause | Implication |
|---|---|---|---|---|---|
| 1 | Trend | Sale price per marla rose 43.8% in rupees from 2019 to 2022 | Dashboard page A; `analysis/12_cpi_sensitivity.png` | General inflation and currency weakness | Compare years only after adjusting for inflation |
| 2 | Trend | After inflation the median price per marla fell 4.7%; Islamabad and Lahore were about flat | Page C: Real vs Nominal | Prices and general inflation rose by similar amounts | A rupee rise is not by itself a real gain |
| 3 | Anomaly | Karachi fell in real terms under both inflation methods (-11% to -13%) | `analysis/12_cpi_sensitivity.png` | Slower nominal growth (25.9%) than other cities | Karachi buyers lost less ground than Lahore or Islamabad buyers |
| 4 | Pattern | Lahore has the lowest 2022 price per marla of the three large samples (3.25M) | `analysis/02_box_city_year.png` | Large supply: most listings are Lahore | Best starting point for a budget buyer |
| 5 | Pattern | Rent for a 5-10 marla house is lowest in Karachi (PKR 50k a month) | `analysis/11_rent_income.png` | Small rental sample (83) | Treat as indicative |
| 6 | Relationship | Area alone explains 74% of price variation; city, year and rooms raise it to 79% | `analysis/07_model_r2.png` | Land is the main cost | Size budget first, then location |
| 7 | Relationship | For the same size (5-10 marla, 2022) the cities are close: Karachi 3.39M against Lahore 3.30M, about 3% apart. A model on both years pools in a 2019 gap and shows 23%, so the gap has closed | Dashboard Page D: Same Size; `analysis/results.txt` | Karachi grew slower (25.9%) than Lahore (51.9%) | Compare cities at the same size, and do not use pooled estimates for 2022 |
| 8 | Relationship | Each extra bathroom goes with about 10% higher price. Houses with 10+ schools nearby list about 13% higher per marla than houses with none (3.59M against 3.17M), but with size and rooms held fixed each school adds only about 0.5% | `analysis/results.txt` | Baths signal newer, larger builds | Amenities matter far less than size |
| 9 | Anomaly | Price is extremely skewed (skew 5.8; log price -0.1) | `analysis/01_price_distribution.png` | A few very expensive houses | Use medians and log scale, never means |
| 10 | Pattern | In 2022, ads saying "brand new" ask 13% to 31% more per marla depending on the city (Karachi highest) | Dashboard Page D: New Premium; `analysis/09_keywords.png` | Condition, and sellers using the words to justify a higher ask | Buyers can negotiate on older houses |
| 11 | Anomaly | Among the 80 areas with 50+ sale listings in 2022, the dearest (Jamshed Town, Karachi, 5.4M per marla) costs 3.5 times the cheapest (Hamza Town, Lahore, 1.55M) | Dashboard Page D: Area Ranking; Page A: City to Area | Neighbourhood status and services | Area matters at least as much as city |
| 12 | Comparison | Rent plus 11 staple foods takes 52% of a PKR 150,000 income in Islamabad, 48% in Lahore, 43% in Karachi (2022). From 2019 to 2022 the monthly cost of rent plus food rose 32% to 36%, against general price rises of about 50%. If pay rose 50%, the share of income fell (59% to 52% in Islamabad, 48% to 43% in Karachi, 52% to 48% in Lahore). If pay did not rise at all, it rose instead (39% to 52%, 32% to 43%, 35% to 48%). | Dashboard Page C; `analysis/13_food_basket.png` | Higher rents in Islamabad outweigh food differences | Of these three, Karachi is the cheapest for a renting family; Peshawar has no rental data |
| 13 | Comparison | A listed home under 5 marla plus food, utilities, school and health takes 87% (Karachi), 91% (Lahore) and 145% (Islamabad) of a typical urban income in 2022 | Page C: Typical Budget | Listed rentals serve better-off tenants | Support for middle incomes should target homes cheaper than those listed |

## Food against house prices, 2019 to 2022

Nominal change in medians. Basket quantities are an assumption, and the months covered differ between the two years.

| City | Staple-food basket | Asking price per marla |
|---|---:|---:|
| Islamabad | 46% | 48% |
| Karachi | 66% | 26% |
| Lahore | 53% | 52% |

## Price model

Ordinary least squares on log price, 80/20 random train and test split (seed 42).

| Model | Test R-squared |
|---|---:|
| Area only | 0.737 |
| + city | 0.741 |
| + year | 0.772 |
| + bedrooms and baths | 0.791 |

A separate 2022 model with nearby amenities reaches 0.874 on 22,971 listings.

**How far to trust it.** Train and test scores are close, so it is not overfitting. It describes asking prices, not sale prices, and it shows association, not cause. We do not forecast: there are only two snapshots with a two-year gap.

## Testing the findings (`pipeline/eda_deep.py`)

14. A 5-10 marla house costs 24 (Lahore) to 39 (Karachi) years of typical urban household income in 2022.
15. Karachi's rise from 32 to 39 years comes from a different mix of areas. In the same areas it is about 29.
16. Karachi's real fall holds up: 95% interval 11% to 14%, and 87% of matched area and size groups fell. Islamabad's change is too uncertain to call.

## Raw-data audit

See `data/clean/audit_checks.csv` and `analysis/audit_missing.png`. Highlights: the numeric and text prices agree on all 29,078 rows of 2022; the `amenities` column holds price text on every row and was dropped; 1,543 houses say 0 bedrooms, meaning not stated.
