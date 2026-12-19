# ui.py
# Small helper functions that draw nice HTML pieces. UI only, no math here.
import streamlit as st

# Colour for each result word (green = good, orange = watch, red = problem)
STATUS_COLORS = {
    "Normal": "green",
    "Underweight": "orange", "Overweight": "orange", "Stunted": "orange",
    "Very tall": "orange", "Above normal (check weight-for-height)": "orange",
    "Obese": "red", "Severely underweight": "red", "Severely stunted": "red",
}


def load_css(path):
    """Read our CSS file and add it to the page."""
    with open(path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def page_header(icon, title, subtitle):
    """Big title at the top of each page."""
    st.markdown(f"""
    <div class="page-header">
      <div class="page-icon">{icon}</div>
      <div><h1>{title}</h1><p>{subtitle}</p></div>
    </div>""", unsafe_allow_html=True)


def result_card(label, value, unit="", status=None, hint="", accent="green"):
    """A card that shows one result, with an optional coloured badge.
    accent = colour of the line on top: green, blue, orange, red, purple, amber."""
    badge = ""
    if status:
        color = STATUS_COLORS.get(status, "blue")
        badge = f'<span class="badge {color}">{status}</span>'
    st.markdown(f"""
    <div class="result-card accent-{accent}">
      <div class="label">{label}</div>
      <div class="value">{value}<span class="unit"> {unit}</span></div>
      {badge}
      <div class="hint">{hint}</div>
    </div>""", unsafe_allow_html=True)


def feature_card(icon, title, text):
    """Small card used on the Home page."""
    st.markdown(f"""
    <div class="feature-card">
      <div class="f-icon">{icon}</div>
      <h3>{title}</h3><p>{text}</p>
    </div>""", unsafe_allow_html=True)


def bmi_bar(bmi):
    """Coloured bar with a marker showing where the BMI falls (scale 15 to 40)."""
    position = min(max((bmi - 15) / 25 * 100, 0), 100)   # turn BMI into 0-100 %
    st.markdown(f"""
    <div class="bmi-bar">
      <div class="marker" style="left:{position}%"></div>
    </div>
    <div class="bmi-labels"><span>15</span><span>18.5</span><span>25</span><span>30</span><span>40</span></div>
    """, unsafe_allow_html=True)


def disclaimer():
    st.markdown('<div class="disclaimer">⚠️ For learning only, not medical advice.</div>',
                unsafe_allow_html=True)


# Colour for each exchange group (same colours as the PDF)
GROUP_CLASS = {"Milk": "blue", "Vegetable": "green", "Fruit": "orange",
               "Starch": "amber", "Meat": "red", "Fat": "purple"}
MEAL_ICONS = {"Breakfast": "🌅", "Mid-morning": "🍎", "Lunch": "🍛",
              "Evening snack": "☕", "Dinner": "🌙"}


def hero(title, subtitle, stats):
    """Big green banner with small stat chips, e.g. stats=[("9", "tools"), ...]."""
    chips = "".join(f'<div class="hero-chip"><b>{n}</b> {label}</div>' for n, label in stats)
    st.markdown(f"""
    <div class="hero">
      <div class="hero-badge">🎓 For UAF nutrition students</div>
      <h1>{title}</h1>
      <p>{subtitle}</p>
      <div class="hero-chips">{chips}</div>
    </div>""", unsafe_allow_html=True)


def exchange_pills(exchanges):
    """Coloured pills: '2 Milk', '4 Vegetable' ..."""
    pills = "".join(
        f'<div class="pill {GROUP_CLASS[g]}"><b>{n}</b><span>{g}</span></div>'
        for g, n in exchanges.items())
    st.markdown(f'<div class="pill-row">{pills}</div>', unsafe_allow_html=True)


def meal_card(meal, time, items):
    """One meal as a card. items = [{"count": 2, "group": "Starch", "example": "..."}]"""
    rows = "".join(
        f'<div class="meal-item"><span class="dot {GROUP_CLASS[it["group"]]}"></span>'
        f'<b>{it["count"]} {it["group"]}</b><span class="ex">1 = {it["example"]}</span></div>'
        for it in items)
    st.markdown(f"""
    <div class="meal-card">
      <div class="meal-head"><span class="meal-icon">{MEAL_ICONS.get(meal, "🍽️")}</span>
        <div><div class="meal-name">{meal}</div><div class="meal-time">{time}</div></div></div>
      {rows}
    </div>""", unsafe_allow_html=True)


def sidebar_footer():
    st.markdown('<div class="side-foot">Made with 💚 in Pakistan<br>v1.0 · For learning only</div>',
                unsafe_allow_html=True)
