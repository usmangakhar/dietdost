# ui.py
# Small helper functions that draw nice HTML pieces. UI only, no math here.
import streamlit as st
from about import APP_NAME, AUTHOR, AUTHOR_ROLE, LINKEDIN_URL, CONTACT_EMAIL   # maker details live in about.py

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


def card(label, value, unit="", status=None, hint="", accent="green"):
    """HTML for one result card, with an optional coloured badge.
    accent = colour of the line on the left: green, blue, orange, red, purple, amber."""
    badge = ""
    if status:
        color = STATUS_COLORS.get(status, "blue")
        badge = f'<span class="badge {color}">{status}</span>'
    return f"""<div class="result-card accent-{accent}">
      <div class="label">{label}</div>
      <div class="value">{value}<span class="unit"> {unit}</span></div>
      {badge}
      <div class="hint">{hint}</div>
    </div>"""


def result_card(*args, **kwargs):
    """One card on its own."""
    st.markdown(card(*args, **kwargs), unsafe_allow_html=True)


def _one_line(html):
    """Remove line breaks and indents, so Markdown never turns our HTML into a code block."""
    return "".join(line.strip() for line in html.splitlines())


def card_row(cards, widths=None):
    """Several cards side by side, all the SAME height (a CSS grid). cards = [card(...), ...]
    widths = e.g. "1fr 2fr" to make the second card twice as wide."""
    columns = widths or f"repeat({len(cards)}, minmax(0, 1fr))"
    html = "".join(_one_line(c) for c in cards)
    st.markdown(f'<div class="card-row" style="--grid:{columns}">{html}</div>',
                unsafe_allow_html=True)


def feature_card(icon, title, text, page):
    """Home page card. The whole card is a link to `page` (see style.css)."""
    with st.container(border=True, key=f"feat_{title.lower().replace(' ', '_')}"):
        st.markdown(f"""
        <div class="f-icon">{icon}</div>
        <div class="f-title">{title}</div><p>{text}</p>""", unsafe_allow_html=True)
        st.page_link(page, label="Open →")


def bmi_bar_html(bmi, cutoffs):
    """Coloured bar (BMI 15 to 40) with a marker. cutoffs = [18.5, 23, 25] or [18.5, 25, 30]."""
    def pos(value):                                  # BMI -> % along the bar
        return round(min(max((value - 15) / 25 * 100, 0), 100), 1)
    a, b, c = (pos(x) for x in cutoffs)
    labels = "".join(f'<span style="left:{pos(x)}%">{x:g}</span>' for x in cutoffs)
    return f"""<div class="bmi-bar" style="background: linear-gradient(90deg,
        #60a5fa 0%, #60a5fa {a}%, #22c55e {a}%, #22c55e {b}%,
        #f97316 {b}%, #f97316 {c}%, #ef4444 {c}%, #ef4444 100%);">
      <div class="marker" style="left:{pos(bmi)}%"></div>
    </div>
    <div class="bmi-labels"><span class="first">15</span>{labels}<span class="last">40</span></div>"""


# Colour for each exchange group (same colours as the PDF)
GROUP_CLASS = {"Milk": "blue", "Vegetable": "green", "Fruit": "orange", "Lentils": "brown",
               "Starch": "amber", "Meat": "red", "Fat": "purple", "Sugar": "pink"}
MEAL_ICONS = {"Breakfast": "🌅", "Snack 1": "🍎", "Lunch": "🍛",
              "Snack 2": "☕", "Dinner": "🍲", "Snack 3": "🌙"}


def exchange_pills(exchanges):
    """Coloured pills: '2 Milk', '4 Vegetable' ..."""
    pills = "".join(
        f'<div class="pill {GROUP_CLASS[g]}"><b>{n}</b><span>{g}</span></div>'
        for g, n in exchanges.items())
    st.markdown(f'<div class="pill-row">{pills}</div>', unsafe_allow_html=True)


def meal_grid(cards_html):
    """All meal cards of one day in a grid: same width and same height for every card."""
    html = "".join(_one_line(c) for c in cards_html)
    st.markdown(f'<div class="meal-grid">{html}</div>', unsafe_allow_html=True)


def meal_card_html(meal, time, items, target=None, actual=None, share=None, ideas=None):
    """HTML for one meal card. items = [{"count": 2, "group": "Starch", "portion": "..."}]
    target/actual = kcal for this meal, share = % of the day, ideas = [(recipe name, kcal), ...]"""
    rows = "".join(
        f'<div class="meal-item"><span class="dot {GROUP_CLASS[it["group"]]}"></span>'
        f'<b>{it["count"]} {it["group"]}</b><span class="ex">{it["portion"]}</span></div>'
        for it in items)
    goal = ""
    if target is not None:
        goal = (f'<div class="meal-goal"><b>{actual} kcal</b><span>target {target} · {share}%</span></div>')
    idea_html = ""
    if ideas:
        chips = "".join(f'<span class="idea">{name} · {kcal} kcal</span>' for name, kcal in ideas)
        idea_html = f'<div class="ideas"><div class="ideas-head">🍽️ Recipe ideas</div>{chips}</div>'
    return f"""<div class="meal-card">
      <div class="meal-head"><span class="meal-icon">{MEAL_ICONS.get(meal, "🍽️")}</span>
        <div><div class="meal-name">{meal}</div><div class="meal-time">{time}</div></div>{goal}</div>
      {rows}{idea_html}
    </div>"""


def meal_card(meal, time, items, **extra):
    st.markdown(meal_card_html(meal, time, items, **extra), unsafe_allow_html=True)


def details_summary(weight, height, age, gender):
    """One line that says which values the page is using."""
    return f"👤 {weight:g} kg · {height:g} cm · {age} years · {gender}"


def button(page, label, style="solid", key="", center=False):
    """A page link that looks like a round button. style = solid, line or white (see style.css)."""
    with st.container(key=f"btn_{style}_{key}{'_center' if center else ''}"):
        st.page_link(page, label=label)


def section_title(before, orange, after="", text=""):
    """Big centred heading with one orange word, e.g. HOW <SMARTDIETPK> WORKS."""
    st.markdown(f'<div class="sec-title">{before} <span>{orange}</span> {after}</div>'
                f'<div class="sec-line"></div>' + (f'<p class="sec-text">{text}</p>' if text else ""),
                unsafe_allow_html=True)


def site_footer(pages):
    """Footer on every page: brand, quick links, contact, disclaimer. pages = [(page, label), ...]"""
    with st.container(key="site_footer"):
        c1, c2, _, c3 = st.columns([1.3, 0.8, 0.35, 1.2])   # empty column = space between sections
        with c1:
            st.markdown(f'''<div class="foot-brand">SmartDiet<span>PK</span></div>
            <div class="foot-small">Smart nutrition helper for Pakistani students.</div>
            <div class="foot-about">Made for nutrition students in Pakistan. Work out BMI, BMR and daily
            calories, look up Pakistani foods in grams or pieces, analyse recipes, and build a 6-meal
            diet chart with the exchange list method, then download it as a PDF.</div>
            <div class="foot-chips"><span>BMI &amp; BMR</span><span>Exchange lists</span>
            <span>Pakistani foods</span><span>Diet chart PDF</span></div>
            <div class="disclaimer">⚠️ For learning only, not medical advice.</div>''',
                        unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="foot-head">Quick links</div>', unsafe_allow_html=True)
            with st.container(key="quick_links"):
                for page, label in pages:
                    st.page_link(page, label=label)
        with c3:
            st.markdown('<div class="foot-head">Contact the maker</div>', unsafe_allow_html=True)
            links = []
            if LINKEDIN_URL:
                links.append(f'<a class="contact" href="{LINKEDIN_URL}" target="_blank">'
                             f'<span class="c-icon">in</span>LinkedIn</a>')
            if CONTACT_EMAIL:
                links.append(f'<a class="contact" href="mailto:{CONTACT_EMAIL}">'
                             f'<span class="c-icon">@</span>{CONTACT_EMAIL}</a>')
            st.markdown(f'''<div class="maker-name">{AUTHOR}</div>
                <div class="maker-role">{AUTHOR_ROLE}</div>
                {"".join(links)}''', unsafe_allow_html=True)
        st.markdown(f'<div class="copyright">© 2026 {APP_NAME} · Made by <b>{AUTHOR}</b> in Pakistan</div>',
                    unsafe_allow_html=True)


# Food icons that float slowly behind every page (pure CSS, they never block clicks)
FLOAT_FOODS = ["🍎", "🥕", "🥦", "🍌", "🥛", "🍚", "🥚", "🍉", "🥗", "🌾", "🍋", "🫘", "🍇", "🥒",
               "🍅", "🥑", "🍐", "🌽", "🧅", "🍊"]


def moving_background():
    spans = "".join(
        f'<span style="left:{(i * 37) % 97}%; animation-delay:-{(i * 3.7) % 30:.1f}s; '
        f'animation-duration:{26 + (i * 5) % 14}s; font-size:{1.6 + (i % 4) * 0.5:.1f}rem">{food}</span>'
        for i, food in enumerate(FLOAT_FOODS))
    st.markdown(f'<div class="food-bg" aria-hidden="true">{spans}</div>', unsafe_allow_html=True)


def close_menu_on_phones():
    """On phones the page menu slides in from the left. After you pick a page
    (that runs the app again) this small script closes it, so the page is not hidden."""
    st.session_state["_runs"] = st.session_state.get("_runs", 0) + 1   # new text each run, so it runs again
    with st.container(key="menu_closer"):
        st.iframe(f"""<script>
          // run {st.session_state["_runs"]}
          const doc = window.parent.document;
          if (window.parent.innerWidth < 768) {{
            const bar = doc.querySelector('[data-testid="stSidebar"]');
            const btn = doc.querySelector('[data-testid="stSidebarCollapseButton"] button');
            if (bar && btn && bar.getBoundingClientRect().right > 0) btn.click();
          }}
        </script>""", height=1)
