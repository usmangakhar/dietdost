# app.py
# UI only. Math lives in calculators.py and growth.py. Look lives in ui.py and style.css.
import os
import streamlit as st
from calculators import calculate_bmi, bmi_category
from calculators import calculate_bmr, calculate_tdee, ACTIVITY_LEVELS
from calculators import calculate_ibw, calculate_protein, PROTEIN_NEEDS
from growth import child_zscore, weight_status, height_status
from foods import search_foods, nutrients_for, get_categories
from recipe import analyze_recipe, food_label
from diet_chart import make_diet_plan, DISEASES, GOALS, MEAL_TIMES
from pdf_export import make_diet_pdf
from ui import load_css, page_header, result_card, feature_card, bmi_bar, disclaimer
from ui import hero, exchange_pills, meal_card, sidebar_footer

st.set_page_config(page_title="DietDost", page_icon="🥗", layout="wide")
# Find style.css next to this file (works on any computer or server)
load_css(os.path.join(os.path.dirname(__file__), "style.css"))

# ================= SIDEBAR: logo, menu, your details =================
with st.sidebar:
    st.markdown('<div class="logo">🥗 DietDost</div>'
                '<div class="logo-sub">Nutrition helper for UAF students</div>',
                unsafe_allow_html=True)

    menu = st.container(key="menu")   # a name, so style.css can style the menu
    page = menu.radio("Menu", ["🏠 Home", "⚖️ BMI", "🔥 Calories (BMR & TDEE)",
                             "🎯 Ideal Weight", "🥚 Protein", "👶 Child Growth",
                             "🍛 Food Database", "🧾 Recipe Analyzer", "📋 Diet Chart"],
                    label_visibility="collapsed")

    st.divider()
    st.markdown("**👤 Your details**")
    weight = st.number_input("Weight (kg)", min_value=1.0, max_value=300.0, value=60.0)
    height = st.number_input("Height (cm)", min_value=50.0, max_value=250.0, value=165.0)
    age = st.number_input("Age (years)", min_value=10, max_value=100, value=25)
    gender = st.radio("Gender", ["Male", "Female"], horizontal=True)
    sidebar_footer()

# ================= PAGES =================
if page == "🏠 Home":
    hero("Assalam o Alaikum! 👋",
         "Your smart nutrition study helper. Calculators, Pakistani foods and diet charts "
         "in one place. Pick a tool from the menu (on phone, tap » at the top left).",
         [("9", "tools"), ("54", "Pakistani foods"), ("WHO", "growth data"), ("PDF", "diet charts")])

    # All tools as cards, 3 per row (on phone they stack)
    cards = [
        ("⚖️", "BMI", "Check body mass index with a colour scale."),
        ("🔥", "Calories", "BMR and TDEE with two formulas."),
        ("🎯", "Ideal Weight", "Devine and Hamwi formulas."),
        ("🥚", "Protein", "Daily protein need for each group."),
        ("👶", "Child Growth", "WHO z-scores for children 0 to 5 years."),
        ("🍛", "Food Database", "Search Pakistani foods in English or Roman Urdu."),
        ("🧾", "Recipe Analyzer", "Add ingredients, get calories per serving."),
        ("📋", "Diet Chart", "Exchange-list diet chart by disease, with PDF."),
    ]
    for start in range(0, len(cards), 3):
        cols = st.columns(3)
        for col, card in zip(cols, cards[start:start + 3]):
            with col:
                feature_card(*card)

elif page == "⚖️ BMI":
    page_header("⚖️", "BMI Calculator", "Body Mass Index from your weight and height")
    bmi = calculate_bmi(weight, height)
    category = bmi_category(bmi)

    c1, c2 = st.columns([1, 2])
    with c1:
        result_card("Your BMI", bmi, "kg/m²", category)
    with c2:
        with st.container(border=True):
            st.markdown("**Where you are on the scale**")
            bmi_bar(bmi)
            st.caption("WHO adult cut-offs. For South Asians, WHO also suggests lower ones "
                       "(normal 18.5 to 22.9, overweight 23 to 24.9, obese 25+).")

elif page == "🔥 Calories (BMR & TDEE)":
    page_header("🔥", "Daily Calories", "How much energy your body uses")
    with st.container(border=True):
        c1, c2 = st.columns(2)
        formula = c1.selectbox("BMR formula", ["Mifflin-St Jeor", "Harris-Benedict"])
        activity = c2.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))

    bmr = calculate_bmr(weight, height, age, gender, formula)
    tdee = calculate_tdee(bmr, activity)
    c1, c2 = st.columns(2)
    with c1:
        result_card("BMR (at rest)", bmr, "kcal/day", hint=f"{formula} formula", accent="blue")
    with c2:
        result_card("TDEE (with activity)", tdee, "kcal/day", accent="orange",
                    hint=f"BMR × {ACTIVITY_LEVELS[activity]}")

elif page == "🎯 Ideal Weight":
    page_header("🎯", "Ideal Body Weight", "A healthy target weight for your height")
    with st.container(border=True):
        ibw_formula = st.radio("Formula", ["Devine", "Hamwi"], horizontal=True)

    ibw = calculate_ibw(height, gender, ibw_formula)
    difference = round(weight - ibw, 1)
    c1, c2 = st.columns(2)
    with c1:
        result_card("Ideal weight", ibw, "kg", hint=f"{ibw_formula} formula, for 5 ft (152 cm) or taller")
    with c2:
        result_card("You vs ideal", f"{difference:+}", "kg", accent="blue",
                    hint="Plus means above ideal, minus means below")

elif page == "🥚 Protein":
    page_header("🥚", "Protein Need", "Grams of protein per day")
    with st.container(border=True):
        group = st.selectbox("Group", list(PROTEIN_NEEDS.keys()))

    protein = calculate_protein(weight, group)
    c1, c2 = st.columns(2)
    with c1:
        result_card("Protein per day", protein, "g", accent="red", hint=f"{PROTEIN_NEEDS[group]} g per kg body weight")
    with c2:
        result_card("Per meal (3 meals)", round(protein / 3), "g", accent="orange", hint="Split evenly across the day")

elif page == "👶 Child Growth":
    page_header("👶", "Child Growth Checker", "WHO Child Growth Standards, 0 to 5 years")
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        child_sex = c1.selectbox("Sex", ["Male", "Female"])
        child_age = c2.number_input("Age (months)", min_value=0, max_value=60, value=12)
        child_weight = c3.number_input("Weight (kg)", min_value=1.0, max_value=40.0, value=9.5)
        child_height = c4.number_input("Height (cm)", min_value=40.0, max_value=130.0, value=75.0)

    wz = child_zscore("weight", child_sex, child_age, child_weight)
    hz = child_zscore("height", child_sex, child_age, child_height)
    c1, c2 = st.columns(2)
    with c1:
        result_card("Weight-for-age", wz, "z", weight_status(wz))
    with c2:
        result_card("Height-for-age", hz, "z", height_status(hz), accent="blue")
    st.caption("Z-score 0 = average child. Between −2 and +2 is the normal range. "
               "Under 2 years, measure length lying down.")

elif page == "🍛 Food Database":
    page_header("🍛", "Pakistani Food Database", "Search in English or Roman Urdu (e.g. roti, daal, anda)")
    st.info("Nutrient values are estimates and still need to be checked by a nutrition expert.")

    c1, c2 = st.columns([2, 1])
    query = c1.text_input("🔍 Search food", placeholder="Type a food name...")
    category = c2.selectbox("Food group", ["All"] + get_categories())
    results = search_foods(query, category)
    st.caption(f"{len(results)} foods found")

    if not results:
        st.warning(f"No food found for '{query}'. Try another spelling.")
    else:
        # Table of matching foods (values per 100 g)
        st.dataframe(
            [{"Food": f["name_en"], "Roman Urdu": f["name_roman"], "Group": f["category"],
              "kcal": f["kcal"], "Protein (g)": f["protein_g"], "Carbs (g)": f["carbs_g"],
              "Fat (g)": f["fat_g"]} for f in results],
            hide_index=True, width="stretch")
        st.caption("Table values are per 100 g.")

        # Pick one food and an amount
        with st.container(border=True):
            c1, c2 = st.columns([2, 1])
            names = [f"{f['name_en']} ({f['name_roman']})" for f in results]
            choice = c1.selectbox("Pick a food", names)
            grams = c2.number_input("Amount (g)", min_value=1, max_value=2000, value=100, step=10)

        food = results[names.index(choice)]
        n = nutrients_for(food, grams)
        c1, c2, c3, c4 = st.columns(4)
        with c1: result_card("Energy", n["kcal"], "kcal")
        with c2: result_card("Protein", n["protein_g"], "g", accent="red")
        with c3: result_card("Carbs", n["carbs_g"], "g", accent="amber")
        with c4: result_card("Fat", n["fat_g"], "g", accent="purple", hint=f"Fibre: {n['fiber_g']} g")

elif page == "🧾 Recipe Analyzer":
    page_header("🧾", "Recipe Analyzer", "Add the ingredients of a recipe to see its nutrients")
    all_names = [food_label(f) for f in search_foods("")]

    with st.container(border=True):
        st.markdown("**Ingredients** (click a cell to change it, use + at the bottom to add a row)")
        # A starting recipe the user can edit: simple chicken pulao
        start_rows = [
            {"Food": "Chicken breast (cooked) (Murgh)", "Grams": 250},
            {"Food": "White rice (boiled) (Chawal)", "Grams": 400},
            {"Food": "Onion (Pyaz)", "Grams": 50},
            {"Food": "Cooking oil (Tail)", "Grams": 20},
        ]
        rows = st.data_editor(
            start_rows, num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "Food": st.column_config.SelectboxColumn("Food", options=all_names, required=True),
                "Grams": st.column_config.NumberColumn("Grams", min_value=1, max_value=5000, step=10),
            })
        servings = st.number_input("Number of servings", min_value=1, max_value=50, value=4)

    ingredients = [(r["Food"], r["Grams"]) for r in rows if r.get("Food")]
    result = analyze_recipe(ingredients, servings)
    total, one = result["total"], result["per_serving"]

    st.markdown(f"#### Per serving (1 of {servings})")
    c1, c2, c3, c4 = st.columns(4)
    with c1: result_card("Energy", one["kcal"], "kcal")
    with c2: result_card("Protein", one["protein_g"], "g", accent="red")
    with c3: result_card("Carbs", one["carbs_g"], "g", accent="amber")
    with c4: result_card("Fat", one["fat_g"], "g", accent="purple", hint=f"Fibre: {one['fiber_g']} g")

    split = result["energy_split"]
    st.caption(f"Whole recipe: {total['kcal']} kcal from {result['total_grams']} g of food. "
               f"Energy from carbs {split['Carbs']}%, protein {split['Protein']}%, fat {split['Fat']}%.")

elif page == "📋 Diet Chart":
    page_header("📋", "Diet Chart Generator", "Exchange list method, based on your details and condition")
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        person_name = c1.text_input("Patient name", value="Patient")
        disease = c2.selectbox("Condition", list(DISEASES.keys()))
        goal = c3.selectbox("Goal", list(GOALS.keys()), index=1)
        c1, c2, c3 = st.columns(3)
        activity = c1.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))
        days = c2.radio("Chart length", [1, 7], horizontal=True, format_func=lambda d: f"{d} day(s)")

    # Same calculators as before: BMR -> TDEE -> diet plan
    bmr = calculate_bmr(weight, height, age, gender)
    tdee = calculate_tdee(bmr, activity)
    plan = make_diet_plan(tdee, goal, disease, days)
    g, t = plan["grams"], plan["totals"]

    c1, c2, c3, c4 = st.columns(4)
    with c1: result_card("Calories", plan["kcal"], "kcal", hint=f"Chart gives {t['kcal']} kcal")
    with c2: result_card("Carbs", g["carbs"], "g", accent="amber", hint=f"Chart gives {t['carbs']} g")
    with c3: result_card("Protein", g["protein"], "g", accent="red", hint=f"Chart gives {t['protein']} g")
    with c4: result_card("Fat", g["fat"], "g", accent="purple", hint=f"Chart gives {t['fat']} g")

    st.markdown("#### Exchanges per day")
    exchange_pills(plan["exchanges"])

    # Each day: meal cards in two columns
    for day, chart in plan["days"].items():
        with st.expander(f"📅 Day {day}", expanded=(day == 1)):
            meals = [m for m, items in chart.items() if items]
            cols = st.columns(2)
            for i, meal in enumerate(meals):
                with cols[i % 2]:
                    meal_card(meal, MEAL_TIMES[meal], chart[meal])

    with st.container(border=True):
        st.markdown("**💡 Tips for this condition**")
        for tip in plan["tips"]:
            st.markdown(f"- {tip}")

    # PDF download
    person = {"Name": person_name, "Age": f"{age} years", "Gender": gender,
              "Weight": f"{weight} kg", "Height": f"{height} cm"}
    pdf_bytes = make_diet_pdf(plan, person)
    st.download_button("⬇️ Download diet chart (PDF)", data=pdf_bytes,
                       file_name=f"diet_chart_{person_name}.pdf", mime="application/pdf",
                       type="primary")

# Disclaimer on every page
disclaimer()
