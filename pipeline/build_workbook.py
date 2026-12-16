"""Builds dashboards/Zameen_Dashboard.twb from dashboards/base.twb (the Tableau-saved
data connection) by adding calculated fields, a budget parameter, worksheets, a
dashboard and a filter action.  Run: python pipeline/build_workbook.py
"""
import re
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "dashboards/base.twb").read_text(encoding="utf-8")
DS = re.search(r"<datasource caption='zameen_clean' inline='true' name='(federated\.[^']+)'", src).group(1)
F = f"[{DS}]"

# ---- calculated fields (added to the main datasource) -----------------------
CALCS = {
    "Calc_KPI_Median": ("Median price per marla (PKR M)", "real", "measure", "quantitative",
                        "ROUND(MEDIAN([price_per_marla])/1000000,2)"),
    "Calc_KPI_Change": ("Nominal change 2019 to 2022 (%)", "real", "measure", "quantitative",
                        "ROUND((MEDIAN(IF [snapshot_year]=2022 THEN [price_per_marla] END)/"
                        "MEDIAN(IF [snapshot_year]=2019 THEN [price_per_marla] END)-1)*100,1)"),
    "Calc_Budget_Share": ("Listings within budget (%)", "real", "measure", "quantitative",
                          "ROUND(SUM(IF [price_per_marla]<=[Parameters].[Parameter 1]*1000000 THEN 1 ELSE 0 END)"
                          "/COUNT([property_id])*100,1)"),
    "Calc_Bin": ("Price per marla band (PKR M)", "real", "dimension", "quantitative",
                 "FLOOR([price_per_marla]/500000)*0.5"),
    "Calc_Median_M": ("Median price per marla (PKR M) - by group", "real", "measure", "quantitative",
                      "MEDIAN([price_per_marla])/1000000"),
}
import csv
_cpi = list(csv.DictReader(open(ROOT / "data/external/cpi.csv")))
_base = float(_cpi[-1]["cpi"])
_case = "CASE [year]*100+[month] " + " ".join(f"WHEN {r['year_month'].replace('-', '')} THEN {r['cpi']}" for r in _cpi) + " END"
CALCS.update({
    "Calc_Real": ("Real price per marla (2022 rupees)", "real", "measure", "quantitative", f"[price_per_marla]*{_base}/({_case})"),
    "Calc_KPI_Real": ("Real change 2019 to 2022 (%)", "real", "measure", "quantitative",
        f"ROUND((MEDIAN(IF [snapshot_year]=2022 THEN [price_per_marla]*{_base}/({_case}) END)/"
        f"MEDIAN(IF [snapshot_year]=2019 THEN [price_per_marla]*{_base}/({_case}) END)-1)*100,1)"),
    "Calc_Size": ("House size", "string", "dimension", "nominal",
        "CASE [size_band] WHEN 'Under 5 marla' THEN '1. <5 M' WHEN '5-10 marla' THEN '2. 5-10 M' "
        "WHEN '10-20 marla' THEN '3. 10-20 M' ELSE '4. 20+ M' END"),
    "Calc_Schools": ("Schools nearby", "string", "dimension", "nominal",
        "IF [nearby_schools]=0 THEN '1. none' ELSEIF [nearby_schools]<=3 THEN '2. 1-3' ELSEIF [nearby_schools]<=9 THEN '3. 4-9' ELSE '4. 10+' END"),
    "Calc_Premium": ("Premium over city median (%)", "real", "measure", "quantitative",
        "MEDIAN([price_per_marla]/{FIXED [city],[snapshot_year],[purpose]: MEDIAN([price_per_marla])}-1)*100"),
    "Calc_BigAgency": ("Large agency", "boolean", "dimension", "nominal",
        "{FIXED [agency]: SUM(IF [purpose]='For Sale' THEN 1 ELSE 0 END)}>=200 AND [agency]<>'Individual seller'"),
    "Calc_Yield": ("Annual rent as % of price", "real", "measure", "quantitative",
        "MEDIAN(IF [purpose]='For Rent' THEN [price_per_marla] END)*12/MEDIAN(IF [purpose]='For Sale' THEN [price_per_marla] END)*100"),
    "Calc_RentShare": ("Monthly rent as % of income", "real", "measure", "quantitative",
        "MEDIAN(IF [purpose]='For Rent' AND [size_band]='5-10 marla' THEN [price] END)/[Parameters].[Parameter 2]*100"),
})
_P = "MAX(MEDIAN([price])-[Parameters].[Parameter 3],0)"
_R = "([Parameters].[Parameter 4]/1200)"
_EMI = f"({_P}*{_R}/(1-POWER(1+{_R},-240)))"
CALCS.update({
    "Calc_Installment": ("Monthly instalment (PKR)", "real", "measure", "quantitative", f"ROUND({_EMI},0)"),
    "Calc_InstShare": ("Instalment as % of income", "real", "measure", "quantitative", f"ROUND({_EMI}/[Parameters].[Parameter 2]*100,0)"),
    "Calc_Verdict": ("Verdict", "string", "measure", "nominal",
        f"IF {_EMI}/[Parameters].[Parameter 2]<=0.4 THEN '1. Can buy' ELSEIF {_EMI}/[Parameters].[Parameter 2]<=0.6 THEN '2. Stretch' ELSE '3. Out of reach' END"),
    "Calc_Enough": ("Enough listings", "boolean", "dimension", "nominal",
        "{FIXED [city],[location]: SUM(IF [purpose]='For Sale' AND [snapshot_year]=2022 AND [size_band]='5-10 marla' THEN 1 ELSE 0 END)}>=30"),
    "Calc_Rent": ("Median monthly rent (PKR)", "real", "measure", "quantitative", "MEDIAN(IF [purpose]='For Rent' THEN [price] END)"),
    "Calc_SaleInst": ("Instalment to buy (PKR)", "real", "measure", "quantitative",
        "ROUND(MAX(MEDIAN(IF [purpose]='For Sale' THEN [price] END)-[Parameters].[Parameter 3],0)*" + _R + "/(1-POWER(1+" + _R + ",-240)),0)"),
    "Calc_Years": ("Years to save a 25% deposit", "real", "measure", "quantitative",
        "ROUND(MEDIAN([price])*0.25/([Parameters].[Parameter 2]*12*0.2),1)"),
})
# monthly cost of 11 staple foods per city (2022 median), from the PBS weekly price reports
_b = [r for r in csv.DictReader(open(ROOT / "data/external/essentials_basket.csv")) if r["year"] == "2022" and int(r["items"]) == 11]
_basket = {c: sorted(float(r["basket_pkr"]) for r in _b if r["city"] == c) for c in {r["city"] for r in _b}}
_bcase = "CASE ATTR([city]) " + " ".join(f"WHEN '{c}' THEN {round(v[len(v) // 2])}" for c, v in sorted(_basket.items())) + " END"
CALCS["Calc_RentShare"] = ("Rent and staple food as % of income", "real", "measure", "quantitative",
    f"(MEDIAN(IF [purpose]='For Rent' AND [size_band]='5-10 marla' THEN [price] END)+{_bcase})/[Parameters].[Parameter 2]*100")
calc_xml = ""
for k, (cap, dt, role, typ, f) in CALCS.items():
    calc_xml += (f"      <column caption='{escape(cap)}' datatype='{dt}' name='[{k}]' role='{role}' type='{typ}'>\n"
                 f"        <calculation class='tableau' formula='{escape(f, {chr(39): '&apos;'})}' />\n      </column>\n")
src = src.replace("      <drill-paths>", calc_xml + "      <drill-paths>", 1)

# ---- parameter datasource ----------------------------------------------------
PARAMS = {
    "Parameter 1": ("Budget (PKR M per marla)", 3, 1, 10, 1),
    "Parameter 2": ("Monthly household income (PKR)", 150000, 50000, 600000, 10000),
    "Parameter 3": ("Savings for down payment (PKR)", 5000000, 0, 30000000, 500000),
    "Parameter 4": ("Mortgage rate % per year (assumption)", 20, 8, 25, 1),
}
def param_col(k, ind="      "):
    cap, val, lo, hi, step = PARAMS[k]
    return (f"{ind}<column caption='{escape(cap)}' datatype='integer' name='[{k}]' param-domain-type='range' role='measure' type='quantitative' value='{val}'>\n"
            f"{ind}  <calculation class='tableau' formula='{val}' />\n{ind}  <range granularity='{step}' max='{hi}' min='{lo}' />\n{ind}</column>\n")
param_ds = ("    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>\n"
            "      <aliases enabled='yes' />\n" + "".join(param_col(k) for k in PARAMS) + "    </datasource>\n")
src = src.replace("  </datasources>", param_ds + "  </datasources>", 1)

# ---- worksheet helpers -------------------------------------------------------
BASECOLS = {
    "city": ("City", "string", "dimension", "nominal", " semantic-role='[City].[Name]'"),
    "purpose": ("Purpose", "string", "dimension", "nominal", ""),
    "snapshot_year": ("Snapshot Year", "integer", "dimension", "quantitative", ""),
    "price_per_marla": ("Price Per Marla", "real", "measure", "quantitative", ""),
    "listing_count": ("Listing Count", "integer", "measure", "quantitative", ""),
    "latitude": ("Latitude", "real", "measure", "quantitative", " semantic-role='[Geographical].[Latitude]'"),
    "longitude": ("Longitude", "real", "measure", "quantitative", " semantic-role='[Geographical].[Longitude]'"),
    "property_id": ("Property Id", "integer", "dimension", "ordinal", ""),
    "year": ("Year", "integer", "dimension", "ordinal", ""),
    "month": ("Month", "integer", "dimension", "ordinal", ""),
    "price": ("Price", "integer", "measure", "quantitative", ""),
    "location": ("Location", "string", "dimension", "nominal", ""),
    "agency": ("Agency", "string", "dimension", "nominal", ""),
    "size_band": ("Size Band", "string", "dimension", "nominal", ""),
    "area_marla": ("Area Marla", "real", "measure", "quantitative", ""),
    "nearby_schools": ("Nearby Schools", "integer", "measure", "quantitative", ""),
}


def deps(base_cols, instances, calcs=()):
    x = f"          <datasource-dependencies datasource='{DS}'>\n"
    for c in base_cols:
        cap, dt, role, typ, sem = BASECOLS[c]
        x += f"            <column caption='{cap}' datatype='{dt}' name='[{c}]' role='{role}'{sem} type='{typ}' />\n"
    for k in calcs:
        cap, dt, role, typ, _ = CALCS[k]
        x += f"            <column caption='{escape(cap)}' datatype='{dt}' name='[{k}]' role='{role}' type='{typ}'>\n" \
             f"              <calculation class='tableau' formula='{escape(CALCS[k][4], {chr(39): '&apos;'})}' />\n            </column>\n"
    for col, deriv, name, typ in instances:
        x += f"            <column-instance column='[{col}]' derivation='{deriv}' name='[{name}]' pivot='key' type='{typ}' />\n"
    x += "          </datasource-dependencies>\n"
    used = sorted({m for c in calcs for m in re.findall(r"\[Parameters\]\.\[(Parameter \d)\]", CALCS[c][4])})
    if used:
        x += ("          <datasource-dependencies datasource='Parameters'>\n"
              + "".join(param_col(k, "            ") for k in used) + "          </datasource-dependencies>\n")
    return x


SALE = ("          <filter class='categorical' column='" + F + ".[purpose]'>\n"
        "            <groupfilter function='member' level='[purpose]' member='&quot;For Sale&quot;' "
        "user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />\n"
        "          </filter>\n")


def sheet(name, title, base_cols, instances, calcs, mark, rows="", cols="", enc="", sale=True, dd="", style_extra="", agg="true", pane_extra=""):
    t = escape(title)
    return (f"    <worksheet name='{escape(name)}'>\n"
            f"      <layout-options>\n        <title>\n          <formatted-text>\n"
            f"            <run bold='true' fontcolor='{INK}' fontsize='10'>{t}</run>\n          </formatted-text>\n        </title>\n      </layout-options>\n"
            f"      <table>\n        <view>\n          <datasources>\n            <datasource caption='zameen_clean' name='{DS}' />\n          </datasources>\n"
            + deps(base_cols, instances, calcs) + (SALE if sale else "") + dd +
            f"          <aggregation value='{agg}' />\n        </view>\n        <style>\n"
            + (f"          <style-rule element='cell'>\n            <format attr='font-size' value='26' />\n            <format attr='font-weight' value='bold' />\n            <format attr='color' value='{TEAL}' />\n          </style-rule>\n" if mark == "Text" else "") + style_extra +
            f"        </style>\n        <panes>\n          <pane selection-relaxation-option='selection-relaxation-allow'>\n"
            f"            <view>\n              <breakdown value='auto' />\n            </view>\n"
            f"            <mark class='{mark}' />\n" + (f"            <encodings>\n{enc}            </encodings>\n" if enc else "") + pane_extra +
            f"          </pane>\n        </panes>\n        <rows>{rows}</rows>\n        <cols>{cols}</cols>\n      </table>\n"
            f"      <simple-id uuid='{{{str(uuid.uuid4()).upper()}}}' />\n    </worksheet>\n")


def r(n):
    return f"{F}.[{n}]"


MEDIAN = ("price_per_marla", "Median", "med:price_per_marla:qk", "quantitative")
CITY = ("city", "None", "none:city:nk", "nominal")
YEAR = ("snapshot_year", "None", "none:snapshot_year:ok", "ordinal")

INK, MUTED, TEAL, GREY, BG = "#0F172A", "#64748B", "#4F46E5", "#94A3B8", "#E9EEF5"
ORANGE = "#4F46E5"
YEAR_PALETTE = (f"          <style-rule element='mark'>\n            <encoding attr='color' field='[none:snapshot_year:ok]' type='palette'>\n"
                f"              <map to='{GREY}'>\n                <bucket>2019</bucket>\n              </map>\n"
                f"              <map to='{ORANGE}'>\n                <bucket>2022</bucket>\n              </map>\n"
                "            </encoding>\n          </style-rule>\n")
SEQ = lambda f: (f"          <style-rule element='mark'>\n            <format attr='mark-labels-show' value='true' />\n            <format attr='mark-labels-cull' value='false' />\n            <encoding attr='color' field='[{f}]' type='interpolated'>\n"
                 "              <color-palette custom='true' name='Zameen Teal' type='ordered-sequential'>\n"
                 "                <color>#E0E7FF</color>\n                <color>#6366F1</color>\n                <color>#1E1B4B</color>\n"
                 "              </color-palette>\n"
                 "            </encoding>\n          </style-rule>\n")
sheets = []
# KPI sheets (text marks)
sheets.append(sheet("KPI Median", "Median PKR M/marla", [], [("Calc_KPI_Median", "User", "usr:Calc_KPI_Median:qk", "quantitative")], ["Calc_KPI_Median"], "Text",
                    enc=f"              <text column='{r('usr:Calc_KPI_Median:qk')}' />\n").replace(
    "<datasource-dependencies datasource='" + DS + "'>\n",
    "<datasource-dependencies datasource='" + DS + "'>\n", 1))
sheets.append(sheet("KPI Listings", "Listings", ["listing_count"],
                    [("listing_count", "Sum", "sum:listing_count:qk", "quantitative")], [], "Text",
                    enc=f"              <text column='{r('sum:listing_count:qk')}' />\n"))
sheets.append(sheet("KPI Change", "Change vs 2019, %", ["snapshot_year"], [("Calc_KPI_Change", "User", "usr:Calc_KPI_Change:qk", "quantitative")], ["Calc_KPI_Change"], "Text",
                    enc=f"              <text column='{r('usr:Calc_KPI_Change:qk')}' />\n"))
sheets.append(sheet("KPI Budget", "In budget, %", ["property_id"], [("Calc_Budget_Share", "User", "usr:Calc_Budget_Share:qk", "quantitative")], ["Calc_Budget_Share"], "Text",
                    enc=f"              <text column='{r('usr:Calc_Budget_Share:qk')}' />\n"))
# Map
sheets.append(sheet("Map", "Price per marla is highest around the big three metros",
                    ["city", "latitude", "longitude", "price_per_marla"],
                    [CITY, MEDIAN, ("latitude", "Avg", "avg:latitude:qk", "quantitative"),
                     ("longitude", "Avg", "avg:longitude:qk", "quantitative")], [], "Circle",
                    rows=r("avg:latitude:qk"), cols=r("avg:longitude:qk"),
                    enc=(f"              <color column='{r('med:price_per_marla:qk')}' />\n"
                         f"              <size column='{r('med:price_per_marla:qk')}' />\n"
                         f"              <lod column='{r('none:city:nk')}' />\n"
                         f"              <text column='{r('none:city:nk')}' />\n"), style_extra=SEQ("med:price_per_marla:qk")))
# Bar by city + year
sheets.append(sheet("Bar City", "Every city got pricier per marla between 2019 and 2022",
                    ["city", "snapshot_year", "price_per_marla"], [CITY, YEAR, MEDIAN], [], "Bar",
                    rows=r("med:price_per_marla:qk"), cols=f"({r('none:city:nk')} * {r('none:snapshot_year:ok')})",
                    enc=(f"              <color column='{r('none:snapshot_year:ok')}' />\n"
                         f"              <text column='{r('med:price_per_marla:qk')}' />\n"), style_extra=YEAR_PALETTE))
# Histogram
sheets.append(sheet("Histogram", "Most houses sell between PKR 1.5M and 4M per marla",
                    ["listing_count"], [("listing_count", "Sum", "sum:listing_count:qk", "quantitative"),
                                        ("Calc_Bin", "None", "none:Calc_Bin:qk", "quantitative")], ["Calc_Bin"], "Bar",
                    rows=r("sum:listing_count:qk"), cols=r("none:Calc_Bin:qk"),
                    dd=f"          <filter class='quantitative' column='{F}.[none:Calc_Bin:qk]' included-values='in-range'>\n            <min>0</min>\n            <max>8</max>\n          </filter>\n",
                    style_extra=f"          <style-rule element='mark'>\n            <format attr='mark-color' value='{TEAL}' />\n          </style-rule>\n"))

def member(col, value):
    return (f"          <filter class='categorical' column='{F}.[{col}]'>\n"
            f"            <groupfilter function='member' level='[{col}]' member='{value}' user:ui-domain='database' "
            "user:ui-enumeration='inclusive' user:ui-marker='enumerate' />\n          </filter>\n")

def inst(name, deriv="User", typ="quantitative", suffix="qk"):
    return (name, deriv, f"{'usr' if deriv == 'User' else 'none'}:{name}:{suffix}", typ)

Y22 = member("none:snapshot_year:ok", "2022")
ONE = lambda colour: f"          <style-rule element='mark'>\n            <format attr='mark-color' value='{colour}' />\n            <format attr='mark-labels-show' value='true' />\n          </style-rule>\n"
MLAB = lambda m: f"              <text column='{r(m)}' />\n"
sheets.append(sheet("KPI Real", "Real change after inflation, %", ["snapshot_year", "year", "month", "price_per_marla"],
    [inst("Calc_KPI_Real")], ["Calc_KPI_Real"], "Text", enc=MLAB("usr:Calc_KPI_Real:qk")))
sheets.append(sheet("Scatter", "Bigger houses cost more in total (2022)", ["area_marla", "price", "city", "property_id", "snapshot_year"],
    [("area_marla", "None", "none:area_marla:qk", "quantitative"), ("price", "None", "none:price:qk", "quantitative"),
     CITY, ("property_id", "None", "none:property_id:ok", "ordinal"), YEAR], [], "Circle",
    rows=r("none:price:qk"), cols=r("none:area_marla:qk"), agg="false", dd=Y22,
    enc=f"              <color column='{r('none:city:nk')}' />\n              <lod column='{r('none:property_id:ok')}' />\n",
    pane_extra="            <trendline enable-confidence-bands='false' enable-instant-analytics='true' enabled='true' exclude-color='true' exclude-intercept='false' fit='linear' />\n"))
sheets.append(sheet("By Size", "Price per marla by size (M = marla)", ["price_per_marla", "size_band", "snapshot_year"],
    [MEDIAN, inst("Calc_Size", "None", "nominal", "nk"), YEAR], ["Calc_Size"], "Bar",
    rows=r("med:price_per_marla:qk"), cols=f"({r('none:Calc_Size:nk')} * {r('none:snapshot_year:ok')})",
    enc=f"              <color column='{r('none:snapshot_year:ok')}' />\n", style_extra=YEAR_PALETTE))
sheets.append(sheet("Amenities", "Do nearby schools raise the price? (2022)", ["price_per_marla", "nearby_schools", "snapshot_year"],
    [MEDIAN, inst("Calc_Schools", "None", "nominal", "nk"), YEAR], ["Calc_Schools"], "Bar", dd=Y22,
    rows=r("med:price_per_marla:qk"), cols=r("none:Calc_Schools:nk"), enc=MLAB("med:price_per_marla:qk"), style_extra=ONE(TEAL)))
sheets.append(sheet("Agencies", "Large agencies: % above or below city median", ["price_per_marla", "agency", "city", "snapshot_year", "purpose", "property_id"],
    [("agency", "None", "none:agency:nk", "nominal"), inst("Calc_Premium"), inst("Calc_BigAgency", "None", "nominal", "nk")],
    ["Calc_Premium", "Calc_BigAgency"], "Bar", dd=member("none:Calc_BigAgency:nk", "true"),
    rows=r("none:agency:nk"), cols=r("usr:Calc_Premium:qk"), enc=MLAB("usr:Calc_Premium:qk"), style_extra=ONE(TEAL)))
sheets.append(sheet("Real vs Nominal", "Price per marla, nominal (left) and after inflation (right). Grey = 2019, indigo = 2022", ["price_per_marla", "city", "snapshot_year", "year", "month"],
    [CITY, YEAR, MEDIAN, ("Calc_Real", "Median", "med:Calc_Real:qk", "quantitative")], ["Calc_Real"], "Circle",
    rows=r("none:city:nk"), cols=f"({r('med:price_per_marla:qk')} + {r('med:Calc_Real:qk')})",
    enc=f"              <color column='{r('none:snapshot_year:ok')}' />\n", style_extra=YEAR_PALETTE))
sheets.append(sheet("Rent Yield", "Yearly rent as % of house price (no rentals in Peshawar)", ["price_per_marla", "purpose", "city", "snapshot_year"],
    [CITY, YEAR, inst("Calc_Yield")], ["Calc_Yield"], "Bar", sale=False,
    rows=r("usr:Calc_Yield:qk"), cols=f"({r('none:city:nk')} * {r('none:snapshot_year:ok')})",
    enc=f"              <color column='{r('none:snapshot_year:ok')}' />\n" + MLAB("usr:Calc_Yield:qk"), style_extra=YEAR_PALETTE))
sheets.append(sheet("Affordability", "Rent (5-10 marla) plus 11 staple foods, as % of your income (2022)", ["price", "purpose", "size_band", "city", "snapshot_year"],
    [CITY, YEAR, inst("Calc_RentShare")], ["Calc_RentShare"], "Bar", sale=False, dd=Y22,
    rows=r("usr:Calc_RentShare:qk"), cols=r("none:city:nk"), enc=MLAB("usr:Calc_RentShare:qk"), style_extra=ONE(TEAL)))

VERDICT = ("          <style-rule element='mark'>\n            <encoding attr='color' field='[usr:Calc_Verdict:nk]' type='palette'>\n"
           + "".join(f"              <map to='{c}'>\n                <bucket>&quot;{v}&quot;</bucket>\n              </map>\n"
                     for c, v in (("#15803D", "1. Can buy"), ("#D97706", "2. Stretch"), ("#B91C1C", "3. Out of reach")))
           + "            </encoding>\n            <format attr='mark-labels-show' value='true' />\n          </style-rule>\n")
SIZE = ("size_band", "None", "none:size_band:nk", "nominal")
HOMES = (member("none:snapshot_year:ok", "2022") + member("none:size_band:nk", "&quot;5-10 marla&quot;"))
loc_sort = f"          <sort class='computed' column='{F}.[none:location:nk]' direction='ASC' using='{F}.[usr:Calc_InstShare:qk]' />\n"
sheets.append(sheet("Home Finder", "Where can we buy a 5-10 marla house? Instalment as % of income, by area (cheapest first)",
    ["city", "location", "price", "snapshot_year", "size_band", "purpose"],
    [("location", "None", "none:location:nk", "nominal"), CITY, inst("Calc_InstShare"), ("Calc_Verdict", "User", "usr:Calc_Verdict:nk", "nominal"),
     inst("Calc_Enough", "None", "nominal", "nk"), SIZE, YEAR],
    ["Calc_InstShare", "Calc_Verdict", "Calc_Enough"], "Bar", dd=HOMES + member("none:Calc_Enough:nk", "true") + loc_sort,
    rows=f"({r('none:city:nk')} / {r('none:location:nk')})", cols=r("usr:Calc_InstShare:qk"),
    enc=f"              <color column='{r('usr:Calc_Verdict:nk')}' />\n" + MLAB("usr:Calc_InstShare:qk"), style_extra=VERDICT + f"          <style-rule element='cell'>\n            <format attr='text-format' field='{F}.[usr:Calc_InstShare:qk]' value='n#,##0' />\n          </style-rule>\n"))
sheets.append(sheet("Rent or Buy", "Monthly cost: renting (left) against a mortgage (right)", ["price", "purpose", "city", "snapshot_year", "size_band"],
    [CITY, inst("Calc_Rent"), inst("Calc_SaleInst"), SIZE, YEAR], ["Calc_Rent", "Calc_SaleInst"], "Bar", sale=False, dd=HOMES,
    rows=r("none:city:nk"), cols=f"({r('usr:Calc_Rent:qk')} + {r('usr:Calc_SaleInst:qk')})", enc="", style_extra=ONE(TEAL)))
sheets.append(sheet("Deposit Years", "Years to save a 25% deposit (saving 20% of income)", ["price", "purpose", "city", "snapshot_year", "size_band"],
    [CITY, inst("Calc_Years"), SIZE, YEAR], ["Calc_Years"], "Bar", dd=HOMES,
    rows=r("none:city:nk"), cols=r("usr:Calc_Years:qk"), enc=MLAB("usr:Calc_Years:qk"), style_extra=ONE(TEAL)))

def whole(field, fmt="n#,##0"):
    return (f"          <style-rule element='cell'>\n            <format attr='text-format' field='{F}.[{field}]' value='{fmt}' />\n"
            "          </style-rule>\n")


for i, sh in enumerate(sheets):
    if sh.startswith("    <worksheet name='Affordability'>"):
        sheets[i] = sh.replace("        <style>\n", "        <style>\n" + whole("usr:Calc_RentShare:qk"), 1)

worksheets = "  <worksheets>\n" + "".join(sheets) + "  </worksheets>\n"
src = re.sub(r"  <worksheets>.*?  </worksheets>\n", lambda m: worksheets, src, flags=re.S)


W, H = 1400, 840
zid = [10]


CARD = ("          <zone-style>\n            <format attr='border-color' value='#E1E6EB' />\n            <format attr='border-style' value='solid' />\n"
        "            <format attr='border-width' value='1' />\n            <format attr='margin' value='6' />\n"
        "            <format attr='background-color' value='#FFFFFF' />\n          </zone-style>\n")


def z(name=None, x=0, y=0, w=0, h=0, extra="", fixed=None):
    if fixed:
        extra += f" fixed-size='{fixed}' is-fixed='true'"
    zid[0] += 1
    n = f" name='{escape(name)}'" if name else ""
    return (f"        <zone h='{h}' id='{zid[0]}'{n} w='{w}' x='{x}' y='{y}'{extra}>\n" + CARD + "        </zone>\n")


def flow(orient, x, y, w, h, inner, fixed=None):
    zid[0] += 1
    fx = f" fixed-size='{fixed}' is-fixed='true'" if fixed else ""
    return (f"        <zone h='{h}' id='{zid[0]}' param='{orient}' type-v2='layout-flow' w='{w}' x='{x}' y='{y}'{fx}>\n"
            + inner + "        </zone>\n")


def banner(head, sub):
    zid[0] += 1
    return (f"        <zone h='11000' id='{zid[0]}' type-v2='text' w='100000' x='0' y='0'>\n          <formatted-text>\n"
            f"            <run bold='true' fontcolor='#FFFFFF' fontsize='20'>{escape(head)}&#10;</run>\n"
            f"            <run fontcolor='#A5B4FC' fontsize='10'>{escape(sub)}</run>\n"
            "          </formatted-text>\n          <zone-style>\n            <format attr='background-color' value='#0F172A' />\n"
            "            <format attr='margin' value='10' />\n          </zone-style>\n        </zone>\n")


def param(n, x, y, w, h):
    return z(None, x, y, w, h, f" param='[Parameters].[Parameter {n}]' type-v2='paramctrl'")


def phone(names):
    return ("      <devicelayouts>\n        <devicelayout name='Phone'>\n"
            "          <size maxheight='1400' minheight='1400' sizing-mode='vscroll' />\n          <zones>\n"
            "            <zone h='100000' id='900' type-v2='layout-basic' w='100000' x='0' y='0'>\n"
            "              <zone h='98000' id='901' param='vert' type-v2='layout-flow' w='98400' x='800' y='1000'>\n"
            + "".join(f"                <zone fixed-size='220' h='12000' id='{902+i}' is-fixed='true' name='{n}' w='98400' x='800' y='{1000+i*12000}' />\n"
                      for i, n in enumerate(names)) +
            "              </zone>\n            </zone>\n          </zones>\n        </devicelayout>\n      </devicelayouts>\n")


def dashboard(name, zones, names, H=H):
    return (f"    <dashboard name='{name}'>\n      <style />\n"
            f"      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />\n"
            f"      <datasources>\n        <datasource caption='zameen_clean' name='{DS}' />\n        <datasource name='Parameters' />\n      </datasources>\n"
            "      <zones>\n        <zone h='100000' id='7' type-v2='layout-basic' w='100000' x='0' y='0'>\n"
            "        <zone h='100000' id='8' type-v2='layout-flow' param='vert' w='100000' x='0' y='0'>\n" + zones +
            f"          <zone-style>\n            <format attr='background-color' value='{BG}' />\n            <format attr='margin' value='12' />\n          </zone-style>\n"
            "        </zone>\n        </zone>\n      </zones>\n" + phone(names) +
            f"      <simple-id uuid='{{{str(uuid.uuid4()).upper()}}}' />\n    </dashboard>\n")


D = "Home Finder - Can we afford it?"
A, B, C = "Page A - Market Overview", "Page B - What Drives Price", "Page C - Affordability"
pages = {A: ["KPI Median", "KPI Listings", "KPI Change", "KPI Real", "KPI Budget", "Map", "Bar City", "Histogram"],
         B: ["Scatter", "By Size", "Amenities", "Agencies"],
         C: ["Real vs Nominal", "Rent Yield", "Affordability"],
         D: ["Home Finder", "Rent or Buy", "Deposit Years"]}

kpis = "".join(z(k, i * 16000, 11000, 16000, 20000, fixed=220) for i, k in enumerate(pages[A][:5]))
kpis += param(1, 80000, 11000, 20000, 20000)
za = (banner("Pakistan Property Market: what does a marla cost?", "Houses for sale  |  Zameen.com 2019 vs 2022  |  PKR per marla (225 sq ft)  |  outliers removed")
      + flow("horz", 0, 11000, 100000, 20000, kpis, fixed=150)
      + flow("horz", 0, 31000, 100000, 40000, z("Map", 0, 31000, 58000, 40000) + z("Bar City", 58000, 31000, 42000, 40000, fixed=560))
      + z("Histogram", 0, 71000, 100000, 29000))
zb = (banner("What drives the price?", "Size, location, nearby schools and who is selling")
      + flow("horz", 0, 11000, 100000, 45000, z("Scatter", 0, 11000, 42000, 45000) + z("Scatter", 42000, 11000, 8000, 45000, f" pane-specification-id='0' param='{F}.[none:city:nk]' type-v2='color'", fixed=130) + z("By Size", 50000, 11000, 50000, 45000))
      + flow("horz", 0, 56000, 100000, 44000, z("Amenities", 0, 56000, 50000, 44000, fixed=600) + z("Agencies", 50000, 56000, 50000, 44000)))
zc = (banner("Where can a middle-class family afford to live?", "Inflation-adjusted prices, rent against price, and rent plus food against your income")
      + z("Real vs Nominal", 0, 11000, 100000, 40000)
      + flow("horz", 0, 51000, 100000, 49000, z("Rent Yield", 0, 51000, 50000, 49000)
             + flow("vert", 50000, 51000, 50000, 49000, param(2, 50000, 51000, 50000, 8000, ) + z("Affordability", 50000, 59000, 50000, 41000))))
zd = (banner("Can our family afford a home here?", "Set your income, savings and loan rate. 5-10 marla houses, 2022 asking prices, 20-year loan, areas with 30+ listings")
      + flow("horz", 0, 6000, 100000, 5000, param(2, 0, 6000, 34000, 5000) + param(3, 34000, 6000, 33000, 5000) + param(4, 67000, 6000, 33000, 5000), fixed=80)
      + flow("horz", 0, 11000, 100000, 17000, z("Rent or Buy", 0, 11000, 56000, 17000) + z("Deposit Years", 56000, 11000, 44000, 17000), fixed=300)
      + z("Home Finder", 0, 28000, 100000, 72000))
boards = "  <dashboards>\n" + dashboard(D, zd, pages[D], H=1700) + dashboard(A, za, pages[A]) + dashboard(B, zb, pages[B]) + dashboard(C, zc, pages[C]) + "  </dashboards>\n"
src = src.replace("  </worksheets>\n", "  </worksheets>\n" + boards, 1)

# ---- filter actions: click a city filters the page --------------------------
action = "  <actions>\n"
for i, (dash, ws) in enumerate([(A, "Bar City"), (A, "Map"), (C, "Rent Yield"), (D, "Deposit Years"), (D, "Rent or Buy")]):
    action += (f"    <action caption='Filter by city ({ws})' name='[Action{i+1}_city]'>\n"
               "      <activation auto-clear='true' type='on-select' />\n"
               f"      <source dashboard='{dash}' type='sheet' worksheet='{ws}' />\n"
               "      <command command='tsc:tsl-filter'>\n        <param name='special-fields' value='all' />\n"
               f"        <param name='target' value='{dash}' />\n      </command>\n    </action>\n")
action += "  </actions>\n"
src = src.replace("  <worksheets>\n", action + "  <worksheets>\n", 1)

# ---- windows -----------------------------------------------------------------
win = "  <windows saved-dpi-scale-factor='1.25' source-height='37'>\n"
for n in [n for v in pages.values() for n in v]:
    win += (f"    <window class='worksheet' name='{n}'>\n      <cards>\n        <edge name='left'>\n          <strip size='160'>\n"
            "            <card type='pages' />\n            <card type='filters' />\n            <card type='marks' />\n"
            "          </strip>\n        </edge>\n        <edge name='top'>\n          <strip size='2147483647'>\n"
            "            <card type='columns' />\n          </strip>\n          <strip size='2147483647'>\n"
            "            <card type='rows' />\n          </strip>\n          <strip size='2147483647'>\n"
            "            <card type='title' />\n          </strip>\n        </edge>\n      </cards>\n    </window>\n")
for dash, names in pages.items():
    mx = " maximized='true'" if dash == D else ""
    win += (f"    <window class='dashboard'{mx} name='{dash}'>\n      <viewpoints>\n"
            + "".join(f"        <viewpoint name='{n}'>\n          <zoom type='entire-view' />\n        </viewpoint>\n" for n in names)
            + "      </viewpoints>\n      <active id='-1' />\n    </window>\n")
win += "  </windows>\n"
src = re.sub(r"  <windows .*?  </windows>\n", lambda m: win, src, flags=re.S)
src = re.sub(r"  <thumbnails>.*?  </thumbnails>\n", "", src, flags=re.S)
(ROOT / "dashboards/Zameen_Dashboard.twb").write_text(src, encoding="utf-8")
print("wrote dashboards/Zameen_Dashboard.twb")

# ---- discrete colours must also be stored on the datasource -------------------
out = ROOT / "dashboards/Zameen_Dashboard.twb"
x = out.read_text(encoding="utf-8")


def palette(field, pairs):
    return (f"          <encoding attr='color' field='{field}' type='palette'>\n"
            + "".join(f"            <map to='{c}'>\n              <bucket>{v}</bucket>\n            </map>\n" for c, v in pairs)
            + "          </encoding>\n")


ds_style = ("      <style>\n        <style-rule element='mark'>\n"
            + palette("[none:snapshot_year:ok]", [(GREY, "2019"), (ORANGE, "2022")])
            + palette("[usr:Calc_Verdict:nk]", [("#15803D", "&quot;1. Can buy&quot;"), ("#D97706", "&quot;2. Stretch&quot;"),
                                                 ("#B91C1C", "&quot;3. Out of reach&quot;")])
            + "        </style-rule>\n      </style>\n")
instances = ("      <column-instance column='[snapshot_year]' derivation='None' name='[none:snapshot_year:ok]' pivot='key' type='ordinal' />\n"
             "      <column-instance column='[Calc_Verdict]' derivation='User' name='[usr:Calc_Verdict:nk]' pivot='key' type='nominal' />\n")
x = x.replace("      <drill-paths>", instances + "      <drill-paths>", 1)
x = re.sub(r"(      <layout [^>]*show-structure[^>]*/>\n)", lambda m: m.group(1) + ds_style, x, count=1)
out.write_text(x, encoding="utf-8")
print("added datasource colours")
