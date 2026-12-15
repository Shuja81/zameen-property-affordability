from docx import Document
from docx.shared import Pt, Inches
import sys
shots="docs/screenshots/"
d=Document()
st=d.styles['Normal']; st.font.name='Times New Roman'; st.font.size=Pt(12)
for n in ['Title','Heading 1','Heading 2']:
    x=d.styles[n]; x.font.color.rgb=None; x.font.name='Times New Roman'
    rpr=x.element.get_or_add_rPr()
    for e in rpr.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}color'): rpr.remove(e)
    for e in rpr.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rFonts'):
        for a in list(e.attrib):
            if 'Theme' in a: del e.attrib[a]
def bl(items):
    for i in items: d.add_paragraph(i,style='List Bullet')
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
def shade(cell,hexc):
    tcPr=cell._tc.get_or_add_tcPr(); sh=OxmlElement('w:shd')
    sh.set(qn('w:val'),'clear'); sh.set(qn('w:color'),'auto'); sh.set(qn('w:fill'),hexc); tcPr.append(sh)
def borders(t):
    tblPr=t._tbl.tblPr; b=OxmlElement('w:tblBorders')
    for k in ['top','left','bottom','right','insideH','insideV']:
        e=OxmlElement('w:'+k); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'BFC7D5'); b.append(e)
    tblPr.append(b)
def table(rows,hdr,widths=None):
    t=d.add_table(rows=1,cols=len(hdr)); borders(t); t.alignment=1
    for i,h in enumerate(hdr):
        c=t.rows[0].cells[i]; c.text=''; r=c.paragraphs[0].add_run(h); r.bold=True; r.font.color.rgb=RGBColor(255,255,255); shade(c,'1F3A5F')
    for n,row in enumerate(rows):
        cs=t.add_row().cells
        for i,v in enumerate(row):
            cs[i].text=str(v)
            if n%2==1: shade(cs[i],'EEF2F8')
    for row in t.rows:
        for c in row.cells:
            for pp in c.paragraphs: pp.paragraph_format.space_before=Pt(3); pp.paragraph_format.space_after=Pt(3)
    return t

def center(text,size,bold=False,after=6):
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(text); r.bold=bold; r.font.size=Pt(size); p.paragraph_format.space_after=Pt(after); return p
hp=d.add_paragraph(); hp.alignment=WD_ALIGN_PARAGRAPH.CENTER
hp.add_run().add_picture(shots+'nust_seecs_header.png',width=Inches(6.0))
for _ in range(3): d.add_paragraph()
center('Data Visualization (Section A)',14,False,30)
center('Lab 14',34,True,6)
center('Lab Task: Project Implementation and Progress Report',18,True,30)
center('Project: Pakistan Property Market Analysis',14,False,4)
center('Zameen.com listings, 2019 vs 2022',12,False,36)
center('Group Members',14,True,8)
t=table([['Shuja Naveed','502379'],['Amna Imran','516513'],['Sumeira Bibi','514592']],['Name','CMS ID'])
d.add_page_break()
d.add_heading('1. Project Overview',1)
d.add_heading('1.1 Project description',2)
d.add_paragraph('Question: which Pakistani city is most affordable for a middle-class family, and how did that change between 2019 and 2022?')
d.add_paragraph('Problem: prices are quoted per property in mixed units (marla, kanal, sq yd, sq ft), and listings contain duplicates and errors, so cities are hard to compare.')
d.add_paragraph('Solution: clean two Zameen.com snapshots in Python, convert every area to marla, compute price per marla, and explore it in an interactive Tableau dashboard (budget slider, city filter, 2019 vs 2022).')
d.add_paragraph('Next: add PBS price data so affordability counts housing and daily essentials.')
d.add_picture('docs/figures/fig_architecture.png',width=Inches(6.3)); d.add_paragraph('Figure 1: Project architecture from raw data to dashboard.')
d.add_heading('1.2 Dataset description',2)
table([
 ['2019 snapshot','Kaggle "Pakistan Property" (Property.csv, Zameen.com)','191,393 rows x 17 columns (semicolon separated)','Aug 2018 to Aug 2019'],
 ['2022 snapshot','GitHub release "Zameen Data Set" (9 CSV files)','29,078 house listings plus about 930k nearby-place rows','2022'],
 ['Cleaned dataset','Output of our Python pipeline','104,538 rows x 34 fields','2019 and 2022 combined']],
 ['Dataset','Source','Size','Period'])
d.add_paragraph('')
d.add_paragraph('Original attributes: property_id, price, area, purpose, type, bedrooms, baths, city, province, latitude, longitude, agency, agent, date, description.')
d.add_paragraph('Derived attributes: price_per_marla, size_band, snapshot_year, month/quarter, keyword flags (corner, brand new, furnished), nearby-amenity counts, is_outlier.')
d.add_paragraph('Data types: numeric, categorical, geographic, temporal and text.')
d.add_heading('1.3 Intended users and benefits',2)
bl(['Middle-class families and first-time buyers comparing cities by what a marla really costs.',
    'Property investors and agents looking for price movement between 2019 and 2022.',
    'Policy analysts and students studying housing affordability in Pakistan.'])
d.add_heading('1.4 Key functionalities',2)
bl(['Headline KPIs: median PKR per marla, number of listings, % change 2019 to 2022, % of listings within a chosen budget.',
    'Budget parameter (1 to 10 million PKR per marla) that updates the in-budget KPI.',
    'Map of cities sized and coloured by median price per marla.',
    'City by year bar chart; clicking a city filters the whole dashboard (filter action).',
    'Histogram of price per marla bands showing where most listings sit.',
    'Planned: pages for affordability index (housing plus essentials), trends over time and size/amenity drivers.'])

d.add_heading('2. Implementation Planned for Today\'s Lab',1)
table([
 ['Data download and profiling','Both datasets downloaded, extracted and profiled; credibility checked.','Python (pandas)','Confirmed data fit for project'],
 ['Cleaning pipeline (11 steps)','Unit conversion to marla, dedup, outlier flags, fills, derived fields, cleaning log and scorecard.','Python script pipeline/clean_zameen.py','One clean, reproducible CSV'],
 ['Dashboard Page A: Market Overview','Four KPIs, budget parameter, map, city bar chart, histogram with a city filter action.','Tableau Desktop (workbook generated by script, opened and verified in Tableau)','Working interactive overview page'],
 ['README and architecture','Pipeline-to-dashboard documentation for the repo.','Markdown','Reproducible project']],
 ['Task','How it contributes','Tools','Expected outcome'])

d.add_heading('3. Project Milestone Status',1)
d.add_heading('Completed (before and during today\'s lab)',2)
bl(['Project plan, research question and visual list (12 views planned).',
    'Data collection: 2019 Kaggle file and 2022 GitHub release downloaded and verified (file size matched).',
    'Data profiling: found that 2019 dates are MM-DD-YYYY, real range is Aug 2018 to Aug 2019, 10,666 duplicate rows, and Peshawar has no 2019 rows.',
    'Cleaning pipeline: 191,393 + 29,078 raw rows reduced to 104,538 clean rows; step-by-step cleaning log and data-quality scorecard.',
    'Dashboard Page A built and verified in Tableau (details in section 4).'])
d.add_heading('In progress',2)
bl(['Dashboard polish: layout and visual design iterated three times; budget control still compact.',
    'Real-price (inflation-adjusted) KPI: currently nominal only, needs CPI.'])
d.add_heading('Not started',2)
bl(['Pages B and C (visuals 5 to 12): affordability index, trends, drivers.',
    'PBS CPI, SPI and census data extraction and join.',
    'Packaged workbook (.twbx), final report and presentation.'])
d.add_heading('Key figures from the cleaned data (For Sale, outliers excluded)',2)
table([
 ['Islamabad','2,416,667 (n=10,460)','3,575,000 (n=603)'],
 ['Karachi','2,812,500 (n=16,242)','3,541,667 (n=5,103)'],
 ['Lahore','2,140,000 (n=31,617)','3,250,000 (n=20,420)'],
 ['Peshawar','no 2019 data','3,300,000 (n=97)']],
 ['City','Median PKR per marla 2019','Median PKR per marla 2022'])
d.add_paragraph('')
d.add_picture(shots+'tableau_bar_city.png',width=Inches(6.3)); d.add_paragraph('Figure 2: Tableau worksheet - median price per marla by city and year (2019 vs 2022).')
d.add_picture(shots+'tableau_histogram.png',width=Inches(6.3)); d.add_paragraph('Figure 3: Tableau worksheet - listings by price per marla band.')
d.add_picture(shots+'tableau_map.png',width=Inches(6.3)); d.add_paragraph('Figure 4: Tableau worksheet - city map sized and coloured by median price per marla.')
d.add_paragraph('Data quality: 2019 had 26.2% individual-seller listings, 8.7% missing bedrooms and 3.5% outliers; 2022 had 38.0%, 5.3% and 3.0%.')

d.add_heading('4. Dashboard Screenshots and Evidence',1)
for f,c in [('tableau_data_source_loaded.jpg','Figure 5: Cleaned data loaded in Tableau (zameen_clean, 34 fields, 104,538 rows).'),
            ('dashboard_page_a_v1.jpg','Figure 6: First version of Page A (before redesign).'),
            ('dashboard_page_a_final.jpg','Figure 7: Final Page A - Market Overview (KPIs, map, city bar chart, histogram).')]:
    d.add_picture(shots+f,width=Inches(6.3)); d.add_paragraph(c)
d.add_paragraph('Interaction: clicking a city filters every view (Islamabad 2019 showed 2.42M per marla across 10,460 listings).')
d.add_paragraph('Files: pipeline/clean_zameen.py, pipeline/build_workbook.py, dashboards/Zameen_Dashboard.twb.')
for sty in d.styles:
    try:
        if sty.type in (1,2,3):
            sty.font.name='Times New Roman'
            rpr=sty.element.get_or_add_rPr(); rf=rpr.find(qn('w:rFonts'))
            if rf is None: rf=OxmlElement('w:rFonts'); rpr.insert(0,rf)
            for a in list(rf.attrib):
                if 'Theme' in a: del rf.attrib[a]
            for a in ('ascii','hAnsi','cs','eastAsia'): rf.set(qn('w:'+a),'Times New Roman')
    except Exception: pass
d.save('docs/SHUJANAVEED(502379)LAB14(DV).docx')
print('saved')
