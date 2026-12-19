# app.py
# UI only. Math lives in calculators.py and growth.py. Look lives in ui.py and style.css.
import streamlit as st
from calculators import calculate_bmi, bmi_category
from calculators import calculate_bmr, calculate_tdee, ACTIVITY_LEVELS
from calculators import calculate_ibw, calculate_protein, PROTEIN_NEEDS
from growth import child_zscore, weight_status, height_status
from foods import search_foods, nutrients_for, get_categories
from ui import load_css, page_header, result_card, feature_card, bmi_bar, disclaimer

st.set_page_config(page_title="DietDost", page_icon="🥗", layout="wide")
load_css("style.css")

# ================= SIDEBAR: logo, menu, your details =================
with st.sidebar:
    st.markdown('<div class="logo">🥗 DietDost</div>'
                '<div class="logo-sub">Nutrition helper for UAF students</div>',
                unsafe_allow_html=True)

    menu = st.container(key="menu")   # a name, so style.css can style the menu
    page = menu.radio("Menu", ["🏠 Home", "⚖️ BMI", "🔥 Calories (BMR & TDEE)",
                             "🎯 Ideal Weight", "🥚 Protein", "👶 Child Growth",
                             "🍛 Food Database"],
                    label_visibility="collapsed")

    st.divider()
    st.markdown("**👤 Your details**")
    weight = st.number_input("Weight (kg)", min_value=1.0, max_value=300.0, value=60.0)
    height = st.number_input("Height (cm)", min_value=50.0, max_value=250.0, value=165.0)
    age = st.number_input("Age (years)", min_value=10, max_value=100, value=25)
    gender = st.radio("Gender", ["Male", "Female"], horizontal=True)

# ================= PAGES =================
if page == "🏠 Home":
    st.markdown("""
    <div class="hero">
      <h1>Assalam o Alaikum! 👋</h1>
      <p>Your nutrition study helper. Pick a tool from the menu (on phone, tap » at the top left).</p>
    </div>""", unsafe_allow_html=True)

    # Two rows of 3 cards (on phone they stack in this same order)
    row1 = st.columns(3)
    with row1[0]: feature_card("⚖️", "BMI", "Check body mass index with a colour scale.")
    with row1[1]: feature_card("🔥", "Calories", "BMR and TDEE with two formulas.")
    with row1[2]: feature_card("🎯", "Ideal Weight", "Devine and Hamwi formulas.")
    row2 = st.columns(3)
    with row2[0]: feature_card("🥚", "Protein", "Daily protein need for each group.")
    with row2[1]: feature_card("👶", "Child Growth", "WHO z-scores for children 0 to 5 years.")
    with row2[2]: feature_card("🍛", "Food Database", "Search Pakistani foods in English or Roman Urdu.")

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
        result_card("BMR (at rest)", bmr, "kcal/day", hint=f"{formula} formula")
    with c2:
        result_card("TDEE (with activity)", tdee, "kcal/day",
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
        result_card("You vs ideal", f"{difference:+}", "kg",
                    hint="Plus means above ideal, minus means below")

elif page == "🥚 Protein":
    page_header("🥚", "Protein Need", "Grams of protein per day")
    with st.container(border=True):
        group = st.selectbox("Group", list(PROTEIN_NEEDS.keys()))

    protein = calculate_protein(weight, group)
    c1, c2 = st.columns(2)
    with c1:
        result_card("Protein per day", protein, "g", hint=f"{PROTEIN_NEEDS[group]} g per kg body weight")
    with c2:
        result_card("Per meal (3 meals)", round(protein / 3), "g", hint="Split evenly across the day")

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
        result_card("Height-for-age", hz, "z", height_status(hz))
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
        with c2: result_card("Protein", n["protein_g"], "g")
        with c3: result_card("Carbs", n["carbs_g"], "g")
        with c4: result_card("Fat", n["fat_g"], "g", hint=f"Fibre: {n['fiber_g']} g")

# Disclaimer on every page
disclaimer()
