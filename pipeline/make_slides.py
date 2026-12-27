"""Builds docs/Zameen_Presentation.pptx (10-minute talk, speaker notes say how each part was done)."""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
S, A = ROOT / "docs/screenshots", ROOT / "docs/analysis"
NAVY, INK, WHITE = RGBColor(0x0F, 0x17, 0x2A), RGBColor(0x1E, 0x29, 0x3B), RGBColor(255, 255, 255)
p = Presentation()
p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)


def slide(title, bullets=(), image=None, notes=""):
    s = p.slides.add_slide(p.slide_layouts[6])
    bar = s.shapes.add_shape(1, 0, 0, p.slide_width, Inches(1.15))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    bar.text_frame.text = title
    r = bar.text_frame.paragraphs[0]
    r.alignment = 1; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = WHITE
    wide = image is not None and Image.open(image).size[0] > 2.2 * Image.open(image).size[1]
    side = bool(bullets and image) and not wide
    if bullets:
        tf = s.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(4.2 if side else 12.3), Inches(5.6)).text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            q = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            q.text = "•  " + b; q.font.size = Pt(19 if side else 24); q.font.color.rgb = INK; q.space_after = Pt(12)
    if image:
        x, w = (Inches(4.9), Inches(8.1)) if side else (Inches(0.5), Inches(12.3))
        y, h = Inches(1.4), Inches(5.8)
        if wide and bullets:
            y, h = Inches(4.05), Inches(3.3)
        iw, ih = Image.open(image).size
        k = min(w / iw, h / ih)
        s.shapes.add_picture(str(image), int(x + (w - iw * k) / 2), int(y + (h - ih * k) / 2), int(iw * k), int(ih * k))
    s.notes_slide.notes_text_frame.text = notes


slide("Pakistan Property Affordability",
      ["Where can a middle-class family afford to live, and how did that change from 2019 to 2022?",
       "Shuja Naveed (502379), Amna Imran (516513), Sumeira Bibi (514592)",
       "Data Visualization, Section A"],
      notes="Question first: can a family afford a home, and where. Users: buyers, renters, banks, agencies, planners.")
slide("Messy data from several sources", ["Zameen listings, 2019 and 2022", "PBS inflation, food prices and household survey", "Mixed units, duplicates, missing values"],
      A / "audit_missing.png",
      notes="The 2019 file uses semicolons; 2022 is split over several tables. Areas come in kanal, marla and square yards. "
            "The amenities column held price text.")
slide("Cleaned in Tableau Prep", ["125,040 rows merged, 104,538 kept", "Outliers flagged, not deleted", "8 data tests pass"],
      ROOT / "docs/architecture/system_architecture.png",
      notes="Flow steps: scope, union, join nearby places, remove duplicates, units, missing values, derived fields, outliers, inflation. "
            "Challenge: listing IDs repeat between years, so the join uses ID and year.")
slide("Prices rose, but not after inflation", ["+43.8% in rupees", "-4.7% after inflation"], S / "dashboard_page_a.png",
      notes="Click a city on the map to filter the page. We use medians because prices are very skewed.")
slide("What drives price", ["Size alone explains 76%", "Schools add little once size is fixed"], S / "page_b.png",
      notes="Regression on log price, tested on unseen listings: 76% with area alone, 81% with city, year and rooms.")
slide("The area matters most", ["Dearest area is 3.5 times the cheapest", "Same size: big cities within 3%"], S / "page_d.png",
      notes="2022 listings, areas with 50 or more adverts. Brand-new adverts ask 13% to 31% more.")
slide("Is the Karachi fall real?", ["11% to 14% lower after inflation", "87% of matched groups fell"], A / "14_like_for_like.png",
      notes="Matched means same area and size band in both years. The interval covers chance only. Islamabad is too uncertain to call.")
slide("Homes cost decades of income", ["24 to 39 years of typical income", "Karachi's apparent rise comes from the mix of areas"], A / "15_price_to_income.png",
      notes="In the same Karachi areas the figure improved from 32 to 29 years. Cheap Bahria Town adverts fell from 51% to 20%.")
slide("Demo: can our family afford a home?", ["Set income, savings and loan rate", "Buying costs several times renting"], S / "home_finder.png",
      notes="Move income to 500,000 and watch areas turn amber and green. The loan rate is our assumption, so it is a slider.")
slide("Rent plus food", ["Karachi 43% of PKR 150,000, Lahore 48%, Islamabad 52%", "Harder or easier since 2019 depends on pay"], S / "rent_food.png",
      notes="PKR 150,000 is a well-above-typical example income. Move the pay slider from 50 to 0 to show both cases. Peshawar has no rental data.")
slide("A typical household struggles", ["Karachi 87%, Lahore 91%, Islamabad 145% of income"], S / "typical_budget.png",
      notes="Middle urban household from the government survey: small listed rental plus food, bills, school and health. "
            "2022 is our estimate and Islamabad has only 13 adverts.")
slide("Recommendations", ["Renters: Karachi is the cheapest of the three", "Buyers: compare areas, not just cities", "Planners: listed homes are far above typical pay"],
      notes="Each point comes from a chart shown earlier.")
slide("Limits and what we learned", ["Asking prices, only two years, some assumptions", "Check the mix of listings before comparing years", "Next: newer data and transport costs"],
      notes="Reflection: we handled complexity by matching units, keeping a log, testing the data and testing our own findings.")
p.save(ROOT / "docs/Zameen_Presentation.pptx")
print("slides", len(p.slides._sldIdLst))
