# ui.py
# Small helper functions that draw nice HTML pieces. UI only, no math here.
import streamlit as st
from about import APP_NAME, AUTHOR, LINKEDIN_URL, CONTACT_EMAIL   # maker details live in about.py

# Colour for each result word (green = good, orange = watch, red = problem)
STATUS_COLORS = {
    "Normal": "green",
    "Underweight": "orange", "Overweight": "orange", "Stunted": "orange",
    "Very tall": "orange", "Above normal (see weight-for-height)": "orange",
    "Wasted": "orange", "Possible risk of overweight": "orange",
    "Severely wasted": "red", "Data error": "red",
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


def feature_card(icon, title, text, page):
    """Home page card. The whole card is a link to `page` (see style.css)."""
    with st.container(border=True, key=f"feat_{title.lower().replace(' ', '_')}"):
        st.markdown(f"""
        <div class="f-icon">{icon}</div>
        <div class="f-title">{title}</div><p>{text}</p>""", unsafe_allow_html=True)
        st.page_link(page, label="Open →")


def bmi_bar(bmi, cutoffs):
    """Coloured bar (BMI 15 to 40) with a marker. cutoffs = [18.5, 23, 25] or [18.5, 25, 30]."""
    def pos(value):                                  # BMI -> % along the bar
        return min(max((value - 15) / 25 * 100, 0), 100)
    a, b, c = (pos(x) for x in cutoffs)
    st.markdown(f"""
    <div class="bmi-bar" style="background: linear-gradient(90deg,
        #60a5fa 0%, #60a5fa {a}%, #22c55e {a}%, #22c55e {b}%,
        #f97316 {b}%, #f97316 {c}%, #ef4444 {c}%, #ef4444 100%);">
      <div class="marker" style="left:{pos(bmi)}%"></div>
    </div>
    <div class="bmi-labels"><span>15</span><span>{cutoffs[0]}</span><span>{cutoffs[1]}</span><span>{cutoffs[2]}</span><span>40</span></div>
    """, unsafe_allow_html=True)


def disclaimer():
    st.markdown('<div class="disclaimer">⚠️ For learning only, not medical advice.</div>',
                unsafe_allow_html=True)
    links = maker_links()
    st.markdown(f'<div class="maker">{APP_NAME} · Made by <b>{AUTHOR}</b>'
                f'{" · " + links if links else ""}</div>', unsafe_allow_html=True)


# Colour for each exchange group (same colours as the PDF)
GROUP_CLASS = {"Milk": "blue", "Vegetable": "green", "Fruit": "orange",
               "Starch": "amber", "Meat": "red", "Fat": "purple", "Sugar": "pink"}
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
        f'<b>{it["count"]}&nbsp;{it["group"]}</b><span class="ex">{it["portion"]}</span></div>'
        for it in items)
    st.markdown(f"""
    <div class="meal-card">
      <div class="meal-head"><span class="meal-icon">{MEAL_ICONS.get(meal, "🍽️")}</span>
        <div><div class="meal-name">{meal}</div><div class="meal-time">{time}</div></div></div>
      {rows}
    </div>""", unsafe_allow_html=True)


def details_summary(weight, height, age, gender):
    """One line that says which values the page is using."""
    return f"👤 {weight:g} kg · {height:g} cm · {age} years · {gender}"


def maker_links():
    """'LinkedIn · Email' links, only for the ones that are filled in."""
    links = []
    if LINKEDIN_URL:
        links.append(f'<a href="{LINKEDIN_URL}" target="_blank">LinkedIn</a>')
    if CONTACT_EMAIL:
        links.append(f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>')
    return " · ".join(links)


def sidebar_footer():
    links = maker_links()
    st.markdown(f'<div class="side-foot">Made by <b>{AUTHOR}</b> 💚 in Pakistan<br>'
                f'{links + "<br>" if links else ""}v1.0 · For learning only</div>',
                unsafe_allow_html=True)
