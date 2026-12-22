# app.py
# UI only. Math lives in calculators.py, growth.py, foods.py, recipe.py and diet_chart.py.
# Look lives in ui.py and style.css.
import os
import streamlit as st
from calculators import (check_body, calculate_bmi, bmi_category, BMI_STANDARDS,
                         healthy_weight_range, calculate_bmr, calculate_tdee, ACTIVITY_LEVELS,
                         calculate_ibw, calculate_protein, protein_groups_for, PROTEIN_NEEDS)
from growth import (check_child, child_zscore, weight_for_height_zscore, is_implausible,
                    weight_status, height_status, wfh_status)
from foods import search_foods, nutrients_for, get_categories, food_label
from recipe import analyze_recipe
from diet_chart import make_diet_plan, conditions_for, allowed_goals, MEAL_TIMES, MEAL_SHARES, meal_kcal
from recipe_library import RECIPES, ideas_for_meal, why_not_suitable, suitable_recipes
from pdf_export import make_diet_pdf
from about import APP_NAME
from ui import (load_css, page_header, result_card, feature_card, bmi_bar, exchange_pills,
                meal_card, meal_card_html, details_summary, button, section_title, site_footer)

HERE = os.path.dirname(__file__)
st.set_page_config(page_title=APP_NAME, page_icon=os.path.join(HERE, "assets", "icon.svg"),
                   layout="wide")
load_css(os.path.join(HERE, "style.css"))
st.logo(os.path.join(HERE, "assets", "logo.svg"), size="large")


# ================= YOUR DETAILS =================
# Kept in st.session_state while you use the app, and in the web address (?w=60&h=165...)
# so a refresh or a shared link keeps them.
DEFAULTS = {"weight": 60.0, "height": 165.0, "age": 25, "gender": "Male"}
URL_KEYS = {"weight": "w", "height": "h", "age": "a", "gender": "g"}


def load_details():
    for key, default in DEFAULTS.items():
        if key not in st.session_state:
            raw = st.query_params.get(URL_KEYS[key])
            try:
                value = type(default)(raw) if raw is not None else default
            except ValueError:
                value = default
            if key == "gender" and value not in ("Male", "Female"):
                value = default
            if key == "age":
                value = min(max(value, 18), 100)
            st.session_state[key] = value
        # Re-save the value so Streamlit keeps it even on pages without the input box
        st.session_state[key] = st.session_state[key]


def save_details_to_url():
    for key, short in URL_KEYS.items():
        st.query_params[short] = str(st.session_state[key])


def details():
    """Returns (weight, height, age, gender)."""
    s = st.session_state
    return s["weight"], s["height"], s["age"], s["gender"]


def details_box():
    """Input boxes for the person's details, at the top of each adult page (works on phones).
    Returns True if the values look possible, otherwise shows the problems and returns False."""
    weight, height, age, gender = details()
    with st.expander(details_summary(weight, height, age, gender) + "  ·  tap to change"):
        c1, c2, c3, c4 = st.columns(4)
        # No min/max on the boxes: every value reaches our own check below, which shows
        # a clear red message (the browser's own message only shows on hover).
        c1.number_input("Weight (kg)", step=0.5, key="weight")
        c2.number_input("Height (cm)", step=0.5, key="height")
        c3.number_input("Age (years, whole)", step=1, key="age",
                        help="These tools are for adults. For children 0 to 5 years use Child Growth.")
        c4.radio("Gender", ["Male", "Female"], horizontal=True, key="gender")
        st.caption("Allowed: weight 25 to 250 kg · height 120 to 220 cm · age 18 to 100 (whole years)")
    problems = check_body(*details()[:3])
    for p in problems:
        st.error(f"⚠️ {p}")
    return not problems


load_details()


# ================= PAGES =================
def home_page():
    n_foods = len(search_foods(""))

    # ---- 1. Hero: big title + button on the left, plate with results on the right ----
    with st.container(key="hero"):
        left, right = st.columns([1.1, 1], vertical_alignment="center")
        with left:
            st.markdown("""
            <div class="hero-side">SmartDietPK</div>
            <span class="hero-tag">🎓 For nutrition students in Pakistan</span>
            <div class="hero-title">Eat smart, <span>the Pakistani way</span></div>
            <div class="hero-bar"></div>
            <p class="hero-text">BMI, calories, Pakistani foods and full diet charts in one place.
            Free, simple, and built for desi food.</p>""", unsafe_allow_html=True)
            button(diet_pg, "Make a diet chart", "solid", "hero")
        with right:
            st.markdown("""
            <div class="hero-visual">
              <div class="plate">🍛</div>
              <div class="float f1"><span class="i">🔥</span><div>Daily calories<b>1,850 kcal</b></div></div>
              <div class="float f2"><span class="i">⚖️</span><div>BMI<b>22.0 · Normal</b></div></div>
              <div class="float f3"><span class="i">🥚</span><div>Protein<b>48 g a day</b></div></div>
            </div>""", unsafe_allow_html=True)

    st.markdown(f"""<div class="strip"><span>WHO growth data</span><span>Mifflin-St Jeor</span>
        <span>Devine formula</span><span>Exchange lists</span><span>{n_foods} desi foods</span></div>""",
                unsafe_allow_html=True)

    # ---- 2. How it works: 3 numbered steps ----
    section_title("How", "SmartDietPK", "works")
    steps = [("01", "📝", "Enter your details", "Weight, height, age and gender. Type them once, every tool uses them."),
             ("02", "🧮", "Pick a tool", "BMI, calories, protein, child growth, foods or recipes."),
             ("03", "📄", "Get your chart", "A full Pakistani diet chart you can download as a PDF.")]
    for col, (num, icon, title, text) in zip(st.columns(3), steps):
        col.markdown(f"""<div class="step"><div class="step-pic"><span class="step-num">{num}</span>
            <div>{icon}</div></div><h3>{title}</h3><p>{text}</p></div>""", unsafe_allow_html=True)
    button(bmi_pg, "Start with BMI", "line", "steps", center=True)

    # ---- 3. Orange banner: who is it for ----
    with st.container(key="banner"):
        st.markdown("""<div class="banner-title">Who is <span>SmartDietPK</span> for?</div>
            <p class="banner-text">Made for people who study, teach and care about food in Pakistan.</p>""",
                    unsafe_allow_html=True)
        people = [("", "🎓", "Students", "Check your class formulas and practise diet charts."),
                  ("mid", "👩‍⚕️", "Dietitians", "Quick numbers and a clean PDF for clients."),
                  ("", "👨‍👩‍👧", "Families", "Know your BMI, calories and child growth.")]
        for col, (cls, icon, title, text) in zip(st.columns(3), people):
            col.markdown(f"""<div class="who {cls}"><div class="w-icon">{icon}</div>
                <h4>{title}</h4><p>{text}</p></div>""", unsafe_allow_html=True)

    # ---- 4. All tools: cards that open the page ----
    section_title("What's inside", "SmartDietPK", "", "Tap any card to open the tool.")
    tools = [
        ("⚖️", "BMI", "South Asian cut-offs.", bmi_pg),
        ("🔥", "Calories", "BMR and TDEE.", calories_pg),
        ("🎯", "Ideal Weight", "Devine formula.", ideal_pg),
        ("🥚", "Protein", "Daily need by group.", protein_pg),
        ("👶", "Child Growth", "WHO z-scores, 0 to 5 years.", child_pg),
        ("🍛", "Food Database", f"{n_foods} Pakistani foods.", food_pg),
        ("🥗", "Recipe Library", "Ready recipes with calories.", library_pg),
        ("📋", "Diet Chart", "By condition, with PDF.", diet_pg),
    ]
    for start in range(0, len(tools), 4):
        for col, (icon, title, text, page) in zip(st.columns(4), tools[start:start + 4]):
            with col:
                feature_card(icon, title, text, page)

    # ---- 5. Diet chart feature: text on the left, sample meal card on the right ----
    st.write("")
    left, right = st.columns([1, 1.1], vertical_alignment="center", gap="large")
    with left:
        st.markdown("""<div class="split-title">Pakistani diet charts <span>in one click</span></div>
            <p class="split-text">Uses the exchange list method you learn in class, with roti, daal,
            chawal and sabzi portions.</p>
            <ul class="split-list"><li>Diabetes, hypertension, kidney and pregnancy</li>
            <li>1-day or 7-day plans</li><li>Beautiful PDF to print or share</li></ul>""",
                    unsafe_allow_html=True)
        button(diet_pg, "Make a diet chart", "line", "split")
    with right:
        sample = meal_card_html("Lunch", "1:30 PM", [
            {"count": 2, "group": "Starch", "portion": "2 small roti"},
            {"count": 2, "group": "Meat", "portion": "60 g chicken salan"},
            {"count": 1, "group": "Vegetable", "portion": "1 cup sabzi"},
            {"count": 1, "group": "Fat", "portion": "1 tsp oil"}])
        st.markdown(f'<div class="preview">{sample}</div>', unsafe_allow_html=True)

    # ---- 6. Last call to action ----
    with st.container(key="cta"):
        st.markdown("""<div class="cta-title">What are you <span>waiting for?</span></div>
            <p class="cta-text">Start with your BMI. It takes 10 seconds and needs no sign up.</p>""",
                    unsafe_allow_html=True)
        button(bmi_pg, "Get started", "solid", "cta")


def bmi_page():
    page_header("⚖️", "BMI Calculator", "Body Mass Index from your weight and height")
    if not details_box():
        return
    weight, height, age, gender = details()
    standard = st.radio("Cut-offs", list(BMI_STANDARDS), horizontal=True,
                        help="South Asians have more health risk at a lower BMI, so WHO suggests "
                             "lower cut-offs for them.")
    bmi = calculate_bmi(weight, height)
    category = bmi_category(bmi, standard)
    low, high = healthy_weight_range(height, standard)

    c1, c2 = st.columns([1, 2])
    with c1:
        result_card("Your BMI", bmi, "kg/m²", category, hint=f"Healthy weight: {low} to {high} kg")
    with c2:
        with st.container(border=True):
            st.markdown("**Where you are on the scale**")
            cutoffs = [upper for upper, _ in BMI_STANDARDS[standard][:3]]
            bmi_bar(bmi, cutoffs)
            st.caption(f"{standard}: underweight under {cutoffs[0]}, normal {cutoffs[0]} to "
                       f"{cutoffs[1] - 0.1:g}, overweight {cutoffs[1]:g} to {cutoffs[2] - 0.1:g}, "
                       f"obese {cutoffs[2]:g}+. For adults 18+ only.")


def calories_page():
    page_header("🔥", "Daily Calories", "How much energy your body uses")
    if not details_box():
        return
    weight, height, age, gender = details()
    with st.container(border=True):
        c1, c2 = st.columns(2)
        formula = c1.selectbox("BMR formula", ["Mifflin-St Jeor", "Harris-Benedict"])
        activity = c2.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))

    try:
        bmr = calculate_bmr(weight, height, age, gender, formula)
    except ValueError as e:
        st.error(f"⚠️ {e}")
        return
    tdee = calculate_tdee(bmr, activity)
    c1, c2 = st.columns(2)
    with c1:
        result_card("BMR (at rest)", bmr, "kcal/day", hint=f"{formula} formula", accent="blue")
    with c2:
        result_card("TDEE (with activity)", tdee, "kcal/day", accent="orange",
                    hint=f"BMR × {ACTIVITY_LEVELS[activity]}")


def ideal_page():
    page_header("🎯", "Ideal Body Weight", "A healthy target weight for your height")
    if not details_box():
        return
    weight, height, age, gender = details()
    with st.container(border=True):
        ibw_formula = st.radio("Formula", ["Devine", "Hamwi"], horizontal=True)

    ibw = calculate_ibw(height, gender, ibw_formula)
    low, high = healthy_weight_range(height)
    c1, c2 = st.columns(2)
    with c1:
        if ibw is None:
            result_card("Ideal weight", "N/A", "", accent="orange",
                        hint="Devine and Hamwi only work from 5 ft (152 cm). Use the healthy range.")
        else:
            difference = round(weight - ibw, 1)
            result_card("Ideal weight", ibw, "kg",
                        hint=f"{ibw_formula} formula · you are {difference:+} kg from it")
    with c2:
        result_card("Healthy weight range", f"{low:g}–{high:g}", "kg", accent="blue",
                    hint="Normal BMI with South Asian cut-offs (18.5 to 22.9)")


def protein_page():
    page_header("🥚", "Protein Need", "Grams of protein per day")
    if not details_box():
        return
    weight, height, age, gender = details()
    groups = protein_groups_for(gender, age)
    with st.container(border=True):
        group = st.selectbox("Group", groups,
                             help="Only groups that fit your age and gender are shown.")

    protein = calculate_protein(weight, group, gender, age)
    c1, c2 = st.columns(2)
    with c1:
        result_card("Protein per day", protein, "g", accent="red",
                    hint=f"{PROTEIN_NEEDS[group]} g per kg body weight")
    with c2:
        result_card("Per meal (3 meals)", round(protein / 3), "g", accent="orange",
                    hint="Split evenly across the day")


def child_page():
    page_header("👶", "Child Growth Checker", "WHO Child Growth Standards, 0 to 5 years")
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        child_sex = c1.selectbox("Sex", ["Male", "Female"])
        child_age = c2.number_input("Age (months, whole)", value=12, step=1)
        child_weight = c3.number_input("Weight (kg)", value=9.5, step=0.1)
        child_height = c4.number_input("Height (cm)", value=75.0, step=0.5,
                                       help="Under 2 years: length lying down.")
        st.caption("Allowed: age 0 to 60 months · weight 0.5 to 40 kg · height 38 to 130 cm. "
                   "When you change the age, update weight and height too.")
    problems = check_child(child_age, child_weight, child_height)
    for p in problems:
        st.error(f"⚠️ {p}")
    if problems:
        return

    wz = child_zscore("weight", child_sex, child_age, child_weight)
    hz = child_zscore("height", child_sex, child_age, child_height)
    fz = weight_for_height_zscore(child_sex, child_age, child_height, child_weight)

    errors = []
    for indicator, name, z in [("weight", "Weight-for-age", wz), ("height", "Height-for-age", hz),
                               ("wfh", "Weight-for-height", fz)]:
        if is_implausible(indicator, z):
            errors.append(f"{name} z-score is {z}. WHO treats this as a measuring or typing error.")
    for e in errors:
        st.error(f"⚠️ {e} Please check the weight, height and age.")
    if errors:
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        result_card("Weight-for-age", wz, "z", weight_status(wz))
    with c2:
        result_card("Height-for-age", hz, "z", height_status(hz), accent="blue")
    with c3:
        name = "Weight-for-length" if child_age < 24 else "Weight-for-height"
        if fz is None:
            result_card(name, "N/A", "", accent="orange", hint="Height is outside the WHO table.")
        else:
            result_card(name, fz, "z", wfh_status(fz), accent="purple")
    st.caption("Z-score 0 = average child. Between −2 and +2 is the normal range. "
               "Under 2 years, measure length lying down.")


def food_page():
    page_header("🍛", "Pakistani Food Database", "Search in English or Roman Urdu (e.g. roti, dal, anda)")
    st.info("Nutrient values are estimates and still need to be checked by a nutrition expert.")

    c1, c2 = st.columns([2, 1])
    query = c1.text_input("🔍 Search food", placeholder="Type a food name...")
    category = c2.selectbox("Food group", ["All"] + get_categories())
    results = search_foods(query, category)
    st.caption(f"{len(results)} {'food' if len(results) == 1 else 'foods'} found")

    if not results:
        st.warning(f"No food found for '{query}'. Try another spelling.")
        return
    st.dataframe(
        [{"Food": food_label(f), "kcal": round(f["kcal"]), "Protein (g)": f["protein_g"],
          "Carbs (g)": f["carbs_g"], "Fat (g)": f["fat_g"], "Fibre (g)": f["fiber_g"]}
         for f in results],
        hide_index=True, width="stretch")
    st.caption("Values are per 100 g.")

    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        names = [food_label(f) for f in results]
        choice = c1.selectbox("Pick a food", names)
        grams = c2.number_input("Amount (g)", value=100.0, step=10.0)

    if not 0 < grams <= 5000:
        st.error(f"⚠️ Amount must be more than 0 and at most 5000 g (you entered {grams:g}).")
        return
    food = results[names.index(choice)]
    n = nutrients_for(food, grams)
    c1, c2, c3, c4 = st.columns(4)
    with c1: result_card("Energy", n["kcal"], "kcal")
    with c2: result_card("Protein", n["protein_g"], "g", accent="red")
    with c3: result_card("Carbs", n["carbs_g"], "g", accent="amber")
    with c4: result_card("Fat", n["fat_g"], "g", accent="purple", hint=f"Fibre: {n['fiber_g']} g")


def recipe_page():
    page_header("🧾", "Recipe Analyzer", "Add the ingredients of a recipe to see its nutrients")
    all_names = [food_label(f) for f in search_foods("")]

    with st.container(border=True):
        st.markdown("**Ingredients** (click a cell to change it, use + at the bottom to add a row)")
        start_rows = [  # a simple chicken pulao the user can edit
            {"Food": "Chicken breast (cooked) (Murgh)", "Grams": 250},
            {"Food": "White rice (boiled) (Chawal)", "Grams": 400},
            {"Food": "Onion (Pyaz)", "Grams": 50},
            {"Food": "Cooking oil (Tail)", "Grams": 20},
        ]
        rows = st.data_editor(
            start_rows, num_rows="dynamic", hide_index=True, width="stretch",
            column_config={
                "Food": st.column_config.SelectboxColumn("Food", options=all_names),
                "Grams": st.column_config.NumberColumn("Grams", step=10),
            })
        servings = st.number_input("Number of servings (whole)", value=4, step=1)

    try:
        result = analyze_recipe([(r.get("Food"), r.get("Grams")) for r in rows], servings)
    except ValueError as e:
        st.error(f"⚠️ {e}")
        return
    for problem in result["skipped"]:
        st.warning(f"⚠️ Not counted: {problem}")
    if result["total_grams"] == 0:
        st.info("Add at least one ingredient with its grams to see the nutrients.")
        return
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


def library_page():
    page_header("🥗", "Recipe Library", "Ready recipes with calories for the whole dish and for each ingredient")
    st.info("📌 Starter recipes, **to be checked** by a dietitian. One serving each. "
            "Nutrients come from the Food Database.")
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        disease = c1.selectbox("Condition", ["Healthy adult", "Diabetes (Type 2)", "Hypertension",
                                             "Pregnancy (2nd/3rd trimester)", "Kidney disease (not on dialysis)"])
        goal = c2.selectbox("Goal", ["Keep weight", "Lose weight", "Gain weight"])
        meal_type = c3.selectbox("Meal", ["All", "Breakfast", "Main", "Snack"])
        show_all = st.toggle("Also show recipes that don't suit this condition", value=False)

    recipes = [r for r in RECIPES if meal_type == "All" or meal_type in r["meals"]]
    if not show_all:
        recipes = [r for r in recipes if not why_not_suitable(r, disease, goal)]
    st.caption(f"{len(recipes)} recipe{'s' if len(recipes) != 1 else ''}")
    for start in range(0, len(recipes), 2):
        for col, r in zip(st.columns(2), recipes[start:start + 2]):
            with col, st.container(border=True):
                t = r["total"]
                tags = "".join(f'<span class="tag">{m}</span>' for m in r["meals"])
                reason = why_not_suitable(r, disease, goal)
                st.markdown(f'''<div class="recipe-top"><b>{r["name"]}</b>
                    <span class="recipe-macros">{r["name_roman"]}</span></div>
                    <div class="recipe-top"><span class="recipe-kcal">{t["kcal"]} kcal</span>
                    <span class="recipe-macros">C {t["carbs_g"]} g · P {t["protein_g"]} g · F {t["fat_g"]} g
                    · {r["grams"]} g</span></div>
                    {tags}<span class="tag check">{r["status"].split(" (")[0]}</span>''', unsafe_allow_html=True)
                if reason:
                    st.error(f"Not suitable: {reason}")
                with st.expander("Ingredients (per ingredient)"):
                    rows = [{"Ingredient": i["food"], "Grams": round(i["grams"]), "kcal": round(i["kcal"]),
                             "Carbs (g)": i["carbs_g"], "Protein (g)": i["protein_g"], "Fat (g)": i["fat_g"]}
                            for i in r["ingredients"]]
                    rows.append({"Ingredient": "TOTAL", "Grams": r["grams"], "kcal": t["kcal"],
                                 "Carbs (g)": t["carbs_g"], "Protein (g)": t["protein_g"], "Fat (g)": t["fat_g"]})
                    st.dataframe(rows, hide_index=True, width="stretch")


def diet_page():
    page_header("📋", "Diet Chart Generator", "Exchange list method, based on your details and condition")
    if not details_box():
        return
    weight, height, age, gender = details()
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        person_name = c1.text_input("Patient name", value="Patient")
        disease = c2.selectbox("Condition", conditions_for(gender, age),
                               help="Pregnancy is shown only for women aged 18 to 50.")
        # The goal starts from the BMI (South Asian cut-offs): lose if 23+, gain if under 18.5
        bmi = calculate_bmi(weight, height)
        suggested = "Lose weight" if bmi >= 23 else "Gain weight" if bmi < 18.5 else "Keep weight"
        goals = allowed_goals(disease)
        goal = c3.selectbox("Goal", goals, index=goals.index(suggested if suggested in goals else "Keep weight"),
                            help=f"Suggested from BMI {bmi} ({bmi_category(bmi, 'South Asian (WHO Asia)')}). "
                                 "Weight loss or gain is not offered in pregnancy.")
        c1, c2, _ = st.columns(3)
        activity = c1.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))
        days = c2.radio("Chart length", [1, 7], horizontal=True, format_func=lambda d: f"{d} day(s)")

    # Same calculators as before: BMR -> TDEE -> diet plan
    try:
        bmr = calculate_bmr(weight, height, age, gender)
    except ValueError as e:
        st.error(f"⚠️ {e}")
        return
    tdee = calculate_tdee(bmr, activity)
    plan = make_diet_plan(tdee, goal, disease, days, weight_kg=weight, gender=gender, age=age)
    g, t = plan["grams"], plan["totals"]
    # The whole chain in one line, so students can follow the maths
    st.markdown(f'''<div class="chain">BMI <b>{bmi}</b> → BMR <b>{bmr}</b> kcal → TDEE <b>{tdee}</b> kcal
        ({activity.split(" (")[0].lower()}) → {goal.lower()} → <b>{plan["kcal"]} kcal</b> a day →
        6 meals (25 / 15 / 25 / 10 / 20 / 5 %)</div>''', unsafe_allow_html=True)
    for w in plan["warnings"]:
        st.warning(f"⚠️ {w}")

    c1, c2, c3, c4 = st.columns(4)
    with c1: result_card("Calories", plan["kcal"], "kcal", hint=f"Chart gives {t['kcal']} kcal")
    with c2: result_card("Carbs", g["carbs"], "g", accent="amber", hint=f"Chart gives {t['carbs']} g")
    with c3: result_card("Protein", g["protein"], "g", accent="red", hint=f"Chart gives {t['protein']} g")
    with c4: result_card("Fat", g["fat"], "g", accent="purple", hint=f"Chart gives {t['fat']} g")

    st.markdown("#### Exchanges per day")
    exchange_pills(plan["exchanges"])

    # Each day: meal cards in time order, two per row (on phones they stack in the same order)
    for day, chart in plan["days"].items():
        with st.expander(f"📅 Day {day}", expanded=(day == 1)):
            meals = [m for m, items in chart.items() if items]
            for start in range(0, len(meals), 2):
                cols = st.columns(2)
                for col, meal in zip(cols, meals[start:start + 2]):
                    with col:
                        target = plan["meal_targets"][meal]
                        ideas = [(r["name"], r["total"]["kcal"])
                                 for r in ideas_for_meal(meal, target, disease, goal)]
                        meal_card(meal, MEAL_TIMES[meal], chart[meal], target=target,
                                  actual=meal_kcal(chart[meal]), share=MEAL_SHARES[meal], ideas=ideas)

    with st.container(border=True):
        st.markdown("**💡 Tips for this condition**")
        for tip in plan["tips"]:
            st.markdown(f"- {tip}")

    person = {"Name": person_name, "Age": f"{age} years", "Gender": gender,
              "Weight": f"{weight:g} kg", "Height": f"{height:g} cm"}
    st.download_button("⬇️ Download diet chart (PDF)", data=make_diet_pdf(plan, person),
                       file_name=f"diet_chart_{person_name}.pdf", mime="application/pdf",
                       type="primary")


# ================= NAVIGATION =================
# Each page has its own web address (e.g. /bmi), so refresh and links keep you on the page.
home_pg = st.Page(home_page, title="Home", icon="🏠", default=True)   # opens at the main address
bmi_pg = st.Page(bmi_page, title="BMI", icon="⚖️", url_path="bmi")
calories_pg = st.Page(calories_page, title="Calories (BMR & TDEE)", icon="🔥", url_path="calories")
ideal_pg = st.Page(ideal_page, title="Ideal Weight", icon="🎯", url_path="ideal-weight")
protein_pg = st.Page(protein_page, title="Protein", icon="🥚", url_path="protein")
child_pg = st.Page(child_page, title="Child Growth", icon="👶", url_path="child-growth")
food_pg = st.Page(food_page, title="Food Database", icon="🍛", url_path="foods")
recipe_pg = st.Page(recipe_page, title="Recipe Analyzer", icon="🧾", url_path="recipe")
library_pg = st.Page(library_page, title="Recipe Library", icon="🥗", url_path="recipes")
diet_pg = st.Page(diet_page, title="Diet Chart", icon="📋", url_path="diet-chart")

# The menu sits at the top, like a website. Pages are grouped into small drop-down lists.
page = st.navigation({"": [home_pg, diet_pg],
                      "Calculators": [bmi_pg, calories_pg, ideal_pg, protein_pg, child_pg],
                      "Food": [food_pg, library_pg, recipe_pg]},
                     position="top")
page.run()
save_details_to_url()
site_footer([(home_pg, "Home"), (bmi_pg, "BMI"), (calories_pg, "Calories"),
             (food_pg, "Food Database"), (diet_pg, "Diet Chart")])
