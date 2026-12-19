# pdf_export.py
# Turns a diet plan (from diet_chart.make_diet_plan) into a PDF file. No Streamlit here.
from datetime import date
from fpdf import FPDF

GREEN = (22, 101, 52)
LIGHT_GREEN = (220, 252, 231)


def make_diet_pdf(plan, person):
    """plan = dictionary from make_diet_plan(). person = {"name":..., "age":..., ...}.
    Returns the PDF as bytes, ready for a download button."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # ---- Title ----
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*GREEN)
    pdf.cell(0, 10, "DietDost - Diet Chart", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, f"Made on {date.today():%d %b %Y}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # ---- Person details ----
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 11)
    for label, value in person.items():
        pdf.cell(0, 6, f"{label}: {value}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Condition: {plan['disease']}   |   Goal: {plan['goal']}", new_x="LMARGIN", new_y="NEXT")
    g = plan["grams"]
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, f"Target: {plan['kcal']} kcal  |  Carbs {g['carbs']} g  |  "
                   f"Protein {g['protein']} g  |  Fat {g['fat']} g", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # ---- Exchanges per day ----
    pdf.set_font("Helvetica", "", 10)
    ex_text = ", ".join(f"{n} {grp}" for grp, n in plan["exchanges"].items())
    pdf.multi_cell(0, 6, f"Daily exchanges: {ex_text}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # ---- One table per day ----
    for day, chart in plan["days"].items():
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(*GREEN)
        pdf.cell(0, 9, f"Day {day}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        for meal, items in chart.items():
            if not items:
                continue
            pdf.set_fill_color(*LIGHT_GREEN)
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 7, f"  {meal}", fill=True, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 10)
            for item in items:
                pdf.multi_cell(0, 5.5, f"    - {item}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # ---- Tips and disclaimer ----
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Tips", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for tip in plan["tips"]:
        pdf.multi_cell(0, 5.5, f"- {tip}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(150, 80, 0)
    pdf.multi_cell(0, 5, "For learning only, not medical advice. Values are estimates for nutrition "
                         "students. Always consult a qualified dietitian.", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
