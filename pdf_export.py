# pdf_export.py
# Makes a beautiful diet chart PDF from a diet plan. No Streamlit here.
import os
from datetime import date
from fpdf import FPDF
from fpdf.fonts import FontFace
from diet_chart import MEAL_TIMES, MEAL_SHARES, item_text, meal_kcal
from about import APP_NAME, AUTHOR

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")

# Brand colours (R, G, B)
BRAND = (245, 124, 0)          # orange (same as the app)
BRAND_DARK = (230, 81, 0)      # dark orange
YELLOW = (255, 179, 0)
CREAM = (255, 246, 234)
SOFT = (255, 228, 196)         # light orange text on the orange band
GREY = (107, 107, 107)
GREY_LIGHT = (255, 250, 243)
BORDER = (240, 228, 212)
TEXT = (26, 26, 26)

# One colour per exchange group (same colours as the app)
GROUP_COLORS = {
    "Milk": (59, 130, 246), "Vegetable": (34, 197, 94), "Fruit": (249, 115, 22),
    "Starch": (202, 138, 4), "Meat": (239, 68, 68), "Fat": (168, 85, 247),
    "Sugar": (219, 39, 119), "Lentils": (141, 110, 99),
}


def tint(rgb, amount=0.88):
    """A very light version of a colour (for backgrounds)."""
    return tuple(round(c + (255 - c) * amount) for c in rgb)


class DietPDF(FPDF):
    """Our own PDF type: adds a header and footer to every page."""

    def header(self):
        # Orange band across the top, with a thin yellow line under it
        self.set_fill_color(*BRAND)
        self.rect(0, 0, 210, 30, style="F")
        self.set_fill_color(*BRAND_DARK)
        self.rect(140, 0, 70, 30, style="F")
        self.set_fill_color(*YELLOW)
        self.rect(0, 30, 210, 1.5, style="F")
        # Logo text
        self.set_xy(15, 8)
        self.set_text_color(255, 255, 255)
        self.set_font("Inter", "B", 22)
        self.cell(60, 10, APP_NAME)
        self.set_xy(15, 18)
        self.set_font("Inter", "", 9)
        self.set_text_color(*SOFT)
        self.cell(80, 5, "Personalised Diet Chart  |  Exchange List Method")
        # Date and website on the right
        self.set_xy(110, 10)
        self.set_font("Inter", "B", 9)
        self.set_text_color(255, 255, 255)
        self.cell(85, 5, f"{date.today():%d %B %Y}", align="R")
        self.set_xy(110, 16)
        self.set_font("Inter", "", 8)
        self.set_text_color(*SOFT)
        self.cell(85, 5, "smartdietpk.streamlit.app", align="R")
        self.set_y(40)

    def footer(self):
        self.set_y(-15)
        self.set_draw_color(*BORDER)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(2)
        self.set_font("Inter", "", 7.5)
        self.set_text_color(*GREY)
        self.cell(140, 5, "For learning only, not medical advice. Always consult a qualified dietitian.  "
                          f"|  Made by {AUTHOR}")
        self.cell(40, 5, f"Page {self.page_no()} of {{nb}}", align="R")


def section_title(pdf, text):
    """Bold title with a small green bar on the left."""
    pdf.ln(3)
    y = pdf.get_y()
    pdf.set_fill_color(*BRAND)
    pdf.rect(15, y + 1, 1.5, 6, style="F")
    pdf.set_xy(19, y)
    pdf.set_font("Inter", "B", 13)
    pdf.set_text_color(*BRAND_DARK)
    pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def patient_card(pdf, person, plan):
    """Light grey rounded box with the patient's details in 3 columns."""
    details = list(person.items()) + [("Condition", plan["disease"]), ("Goal", plan["goal"])]
    rows = (len(details) + 2) // 3
    y = pdf.get_y()
    height = rows * 12 + 6
    pdf.set_fill_color(*GREY_LIGHT)
    pdf.set_draw_color(*BORDER)
    pdf.rect(15, y, 180, height, style="DF", round_corners=True, corner_radius=3)
    for i, (label, value) in enumerate(details):
        x = 21 + (i % 3) * 60
        row_y = y + 4 + (i // 3) * 12
        pdf.set_xy(x, row_y)
        pdf.set_font("Inter", "", 7.5)
        pdf.set_text_color(*GREY)
        pdf.cell(55, 4, label.upper())
        pdf.set_xy(x, row_y + 4)
        pdf.set_font("Inter", "B", 10 if len(str(value)) <= 22 else 8.5)   # long text smaller
        pdf.set_text_color(*TEXT)
        pdf.cell(55, 5, str(value))
    pdf.set_y(y + height + 4)


def stat_tiles(pdf, plan):
    """Four coloured boxes: calories, carbs, protein, fat."""
    g = plan["grams"]
    tiles = [("CALORIES", f"{plan['kcal']}", "kcal / day", BRAND),
             ("CARBS", f"{g['carbs']}", "grams", GROUP_COLORS["Starch"]),
             ("PROTEIN", f"{g['protein']}", "grams", GROUP_COLORS["Meat"]),
             ("FAT", f"{g['fat']}", "grams", GROUP_COLORS["Fat"])]
    y = pdf.get_y()
    for i, (label, value, unit, color) in enumerate(tiles):
        x = 15 + i * 46
        pdf.set_fill_color(*tint(color))
        pdf.rect(x, y, 42, 24, style="F", round_corners=True, corner_radius=3)
        pdf.set_fill_color(*color)
        pdf.rect(x, y, 42, 1.5, style="F")
        pdf.set_xy(x + 4, y + 4)
        pdf.set_font("Inter", "", 7.5)
        pdf.set_text_color(*GREY)
        pdf.cell(34, 4, label)
        pdf.set_xy(x + 4, y + 9)
        pdf.set_font("Inter", "B", 18)
        pdf.set_text_color(*color)
        pdf.cell(34, 8, value)
        pdf.set_xy(x + 4, y + 17)
        pdf.set_font("Inter", "", 7.5)
        pdf.set_text_color(*GREY)
        pdf.cell(34, 4, unit)
    pdf.set_y(y + 30)


def exchange_chips(pdf, exchanges):
    """Coloured pills like '2  Milk' for each exchange group."""
    y = pdf.get_y()
    x = 15
    width = min(28, (180 - 2 * (len(exchanges) - 1)) / len(exchanges))   # fit on one line
    for group, n in exchanges.items():
        color = GROUP_COLORS[group]
        pdf.set_fill_color(*tint(color))
        pdf.rect(x, y, width, 9, style="F", round_corners=True, corner_radius=4.5)
        pdf.set_xy(x, y + 2)
        pdf.set_font("Inter", "B", 9)
        pdf.set_text_color(*color)
        pdf.cell(width, 5, f"{n}  {group}", align="C")
        x += width + 2
    pdf.set_y(y + 13)


def day_table(pdf, day, chart, times=MEAL_TIMES):
    """A table for one day. If it will not fit on this page, start a new page."""
    with pdf.offset_rendering() as test:     # draw it "invisibly" first to measure
        draw_day(test, day, chart, times)
    if test.page_break_triggered:
        pdf.add_page()
    draw_day(pdf, day, chart, times)


def draw_day(pdf, day, chart, times=MEAL_TIMES):
    """Time, meal and what to eat, as a table."""
    section_title(pdf, f"Day {day}")
    pdf.set_fill_color(255, 255, 255)
    pdf.set_font("Inter", "", 8.5)
    pdf.set_text_color(*TEXT)
    pdf.set_draw_color(*BORDER)
    heading = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=BRAND_DARK)
    with pdf.table(col_widths=(22, 30, 128), line_height=4.2, padding=1.6,
                   headings_style=heading, cell_fill_color=GREY_LIGHT,
                   cell_fill_mode="ROWS", borders_layout="HORIZONTAL_LINES",
                   text_align=("LEFT", "LEFT", "LEFT")) as table:
        table.row(["Time", "Meal", "What to eat (exchanges and portions)"])
        for meal, items in chart.items():
            if not items:
                continue
            lines = "\n".join(item_text(it) for it in items)
            row = table.row()
            row.cell(times[meal])
            row.cell(f"{meal}\n{meal_kcal(items)} kcal ({MEAL_SHARES[meal]}%)", style=FontFace(emphasis="BOLD"))
            row.cell(lines)
    pdf.ln(2)


def tips_box(pdf, tips):
    """Light green box with the tips for this condition."""
    height = len(tips) * 6 + 6
    if pdf.get_y() + height + 30 > 277:       # title + box + signature must fit
        pdf.add_page()
    section_title(pdf, "Tips for this condition")
    y = pdf.get_y()
    pdf.set_fill_color(*CREAM)
    pdf.rect(15, y, 180, height, style="F", round_corners=True, corner_radius=3)
    pdf.set_fill_color(*BRAND)
    pdf.rect(15, y, 1.5, height, style="F")
    pdf.set_font("Inter", "", 9.5)
    pdf.set_text_color(*TEXT)
    for i, tip in enumerate(tips):
        pdf.set_xy(21, y + 3 + i * 6)
        pdf.cell(170, 6, f"\u2022  {tip}")
    pdf.set_y(y + height + 4)


def signature_line(pdf):
    """Space for the dietitian/teacher to sign."""
    if pdf.get_y() > 265:
        pdf.add_page()
    y = pdf.get_y() + 6
    pdf.set_draw_color(*GREY)
    pdf.line(15, y, 85, y)
    pdf.line(125, y, 195, y)
    pdf.set_font("Inter", "", 8)
    pdf.set_text_color(*GREY)
    pdf.set_xy(15, y + 1)
    pdf.cell(70, 5, "Checked by (dietitian / teacher)")
    pdf.set_xy(125, y + 1)
    pdf.cell(70, 5, "Date")


def make_diet_pdf(plan, person):
    """plan = dictionary from make_diet_plan(). person = {"Name": ..., "Age": ...}.
    Returns the PDF as bytes, ready for a download button."""
    pdf = DietPDF()
    pdf.add_font("Inter", "", os.path.join(FONT_DIR, "Inter-400.ttf"))
    pdf.add_font("Inter", "B", os.path.join(FONT_DIR, "Inter-700.ttf"))
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    section_title(pdf, "Patient details")
    patient_card(pdf, person, plan)
    section_title(pdf, "Daily targets")
    stat_tiles(pdf, plan)
    section_title(pdf, "Exchanges per day")
    exchange_chips(pdf, plan["exchanges"])

    for day, chart in plan["days"].items():
        day_table(pdf, day, chart, plan.get("times", MEAL_TIMES))

    tips_box(pdf, plan["tips"])
    signature_line(pdf)
    return bytes(pdf.output())
