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
calc_xml = ""
for k, (cap, dt, role, typ, f) in CALCS.items():
    calc_xml += (f"      <column caption='{escape(cap)}' datatype='{dt}' name='[{k}]' role='{role}' type='{typ}'>\n"
                 f"        <calculation class='tableau' formula='{escape(f, {chr(39): '&apos;'})}' />\n      </column>\n")
src = src.replace("      <drill-paths>", calc_xml + "      <drill-paths>", 1)

# ---- parameter datasource ----------------------------------------------------
param_ds = ("    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>\n"
            "      <aliases enabled='yes' />\n"
            "      <column caption='Budget (PKR M per marla)' datatype='integer' name='[Parameter 1]' "
            "param-domain-type='range' role='measure' type='quantitative' value='3'>\n"
            "        <calculation class='tableau' formula='3' />\n"
            "        <range granularity='1' max='10' min='1' />\n      </column>\n    </datasource>\n")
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
    if "Calc_Budget_Share" in calcs:
        x += ("          <datasource-dependencies datasource='Parameters'>\n"
              "            <column caption='Budget (PKR M per marla)' datatype='integer' name='[Parameter 1]' "
              "param-domain-type='range' role='measure' type='quantitative' value='3'>\n"
              "              <calculation class='tableau' formula='3' />\n              <range granularity='1' max='10' min='1' />\n"
              "            </column>\n          </datasource-dependencies>\n")
    return x


SALE = ("          <filter class='categorical' column='" + F + ".[purpose]'>\n"
        "            <groupfilter function='member' level='[purpose]' member='&quot;For Sale&quot;' "
        "user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />\n"
        "          </filter>\n")


def sheet(name, title, base_cols, instances, calcs, mark, rows="", cols="", enc="", sale=True, dd="", style_extra=""):
    t = escape(title)
    return (f"    <worksheet name='{escape(name)}'>\n"
            f"      <layout-options>\n        <title>\n          <formatted-text>\n"
            f"            <run bold='true' fontcolor='{INK}' fontsize='10'>{t}</run>\n          </formatted-text>\n        </title>\n      </layout-options>\n"
            f"      <table>\n        <view>\n          <datasources>\n            <datasource caption='zameen_clean' name='{DS}' />\n          </datasources>\n"
            + deps(base_cols, instances, calcs) + (SALE if sale else "") + dd +
            f"          <aggregation value='true' />\n        </view>\n        <style>\n"
            + (f"          <style-rule element='cell'>\n            <format attr='font-size' value='26' />\n            <format attr='font-weight' value='bold' />\n            <format attr='color' value='{TEAL}' />\n          </style-rule>\n" if mark == "Text" else "") + style_extra +
            f"        </style>\n        <panes>\n          <pane selection-relaxation-option='selection-relaxation-allow'>\n"
            f"            <view>\n              <breakdown value='auto' />\n            </view>\n"
            f"            <mark class='{mark}' />\n" + (f"            <encodings>\n{enc}            </encodings>\n" if enc else "") +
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

worksheets = "  <worksheets>\n" + "".join(sheets) + "  </worksheets>\n"
src = re.sub(r"  <worksheets>.*?  </worksheets>\n", lambda m: worksheets, src, flags=re.S)


sheet_names = ["KPI Median", "KPI Listings", "KPI Change", "KPI Budget", "Map", "Bar City", "Histogram"]
PHONE = ("      <devicelayouts>\n        <devicelayout name='Phone'>\n"
         "          <size maxheight='1400' minheight='1400' sizing-mode='vscroll' />\n          <zones>\n"
         "            <zone h='100000' id='200' type-v2='layout-basic' w='100000' x='0' y='0'>\n"
         "              <zone h='98000' id='201' param='vert' type-v2='layout-flow' w='98400' x='800' y='1000'>\n"
         + "".join(f"                <zone fixed-size='160' h='14000' id='{202+i}' is-fixed='true' name='{n}' w='98400' x='800' y='{1000+i*14000}' />\n"
                   for i, n in enumerate(sheet_names)) +
         "              </zone>\n            </zone>\n          </zones>\n        </devicelayout>\n      </devicelayouts>\n")
# ---- dashboard ---------------------------------------------------------------
DASH = "Page A - Market Overview"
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


title = ("        <zone h='11000' id='9' type-v2='text' w='100000' x='0' y='0'>\n          <formatted-text>\n"
         "            <run bold='true' fontcolor='#FFFFFF' fontsize='20'>Pakistan Property Market: what does a marla cost?&#10;</run>\n"
         "            <run fontcolor='#A5B4FC' fontsize='10'>Houses for sale  |  Zameen.com 2019 vs 2022  |  PKR per marla (225 sq ft)  |  outliers removed</run>\n"
         "          </formatted-text>\n          <zone-style>\n            <format attr='background-color' value='#0F172A' />\n            <format attr='margin' value='10' />\n          </zone-style>\n        </zone>\n")
kp = ["KPI Median", "KPI Listings", "KPI Change", "KPI Budget"]
kpis = "".join(z(k, i * 20000, 11000, 20000, 20000, fixed=250) for i, k in enumerate(kp))
kpis += z(None, 80000, 11000, 20000, 20000, " param='[Parameters].[Parameter 1]' type-v2='paramctrl'")
row1 = flow("horz", 0, 11000, 100000, 20000, kpis, fixed=150)
row2 = flow("horz", 0, 31000, 100000, 40000,
            z("Map", 0, 31000, 58000, 40000) + z("Bar City", 58000, 31000, 42000, 40000, fixed=560))
zones = title + row1 + row2 + z("Histogram", 0, 71000, 100000, 29000)
dashboard = (f"  <dashboards>\n    <dashboard name='{DASH}'>\n      <style />\n"
             f"      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />\n"
             f"      <datasources>\n        <datasource caption='zameen_clean' name='{DS}' />\n        <datasource name='Parameters' />\n      </datasources>\n"
             f"      <zones>\n        <zone h='100000' id='7' type-v2='layout-basic' w='100000' x='0' y='0'>\n"
             f"        <zone h='100000' id='8' type-v2='layout-flow' param='vert' w='100000' x='0' y='0'>\n"
             + zones.replace("\n        <zone", "\n        <zone") +
             f"          <zone-style>\n            <format attr='background-color' value='{BG}' />\n            <format attr='margin' value='12' />\n          </zone-style>\n"
             "        </zone>\n        </zone>\n      </zones>\n" + PHONE +
             f"      <simple-id uuid='{{{str(uuid.uuid4()).upper()}}}' />\n    </dashboard>\n  </dashboards>\n")
src = src.replace("  </worksheets>\n", "  </worksheets>\n" + dashboard, 1)

# ---- filter action: click a city/bar/map point filters the whole dashboard ---
action = "  <actions>\n"
for i, ws in enumerate(["Bar City", "Map"]):
    action += (f"    <action caption='Filter by city ({ws})' name='[Action{i+1}_city]'>\n"
               "      <activation auto-clear='true' type='on-select' />\n"
               f"      <source dashboard='{DASH}' type='sheet' worksheet='{ws}' />\n"
               "      <command command='tsc:tsl-filter'>\n"
               "        <param name='special-fields' value='all' />\n"
               f"        <param name='target' value='{DASH}' />\n"
               "      </command>\n    </action>\n")
action += "  </actions>\n"
src = src.replace("  <worksheets>\n", action + "  <worksheets>\n", 1)

# ---- windows -----------------------------------------------------------------
names = ["KPI Median", "KPI Listings", "KPI Change", "KPI Budget", "Map", "Bar City", "Histogram"]
win = "  <windows saved-dpi-scale-factor='1.25' source-height='37'>\n"
for n in names:
    win += (f"    <window class='worksheet' name='{n}'>\n      <cards>\n        <edge name='left'>\n          <strip size='160'>\n"
            "            <card type='pages' />\n            <card type='filters' />\n            <card type='marks' />\n"
            "          </strip>\n        </edge>\n        <edge name='top'>\n          <strip size='2147483647'>\n"
            "            <card type='columns' />\n          </strip>\n          <strip size='2147483647'>\n"
            "            <card type='rows' />\n          </strip>\n          <strip size='2147483647'>\n"
            "            <card type='title' />\n          </strip>\n        </edge>\n      </cards>\n    </window>\n")
win += (f"    <window class='dashboard' maximized='true' name='{DASH}'>\n      <viewpoints>\n"
        + "".join(f"        <viewpoint name='{n}'>\n          <zoom type='entire-view' />\n        </viewpoint>\n" for n in names) +
        "      </viewpoints>\n      <active id='-1' />\n    </window>\n  </windows>\n")
src = re.sub(r"  <windows .*?  </windows>\n", lambda m: win, src, flags=re.S)
src = re.sub(r"  <thumbnails>.*?  </thumbnails>\n", "", src, flags=re.S)
(ROOT / "dashboards/Zameen_Dashboard.twb").write_text(src, encoding="utf-8")
print("wrote dashboards/Zameen_Dashboard.twb")
