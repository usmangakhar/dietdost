# app.py
# UI only. Math lives in calculators.py, growth.py, foods.py, recipe.py and diet_chart.py.
# Look lives in ui.py and style.css.
import os
import streamlit as st
from calculators import (check_body, calculate_bmi, bmi_category, BMI_STANDARDS,
                         healthy_weight_range, calculate_bmr, calculate_tdee, ACTIVITY_LEVELS,
                         calculate_ibw, calculate_protein, protein_groups_for, PROTEIN_NEEDS,
                         feet_inches_to_cm, cm_to_feet_inches, bmi_steps, bmr_steps, tdee_steps)
from growth import (check_child, child_zscore, weight_for_height_zscore, is_implausible,
                    weight_status, height_status, wfh_status)
from foods import search_foods, nutrients_for, get_categories, food_label, piece_text, grams_for
from recipe import analyze_recipe
from diet_chart import (make_diet_plan, conditions_for, allowed_goals, MEAL_TIMES, MEAL_SHARES, meal_kcal,
                        format_amount, DISEASES, GOAL_STEPS, goal_change, ALLERGY_WORDS, DIET_TYPE_WORDS,
                        FOOD_CHOICES, prefs_from_form, AMDR, default_split, check_split,
                        KIDNEY_PROTEIN_STEPS)
from mnt import mnt_card, OUR_READING
from recipe_library import (RECIPES, ideas_for_meal, why_not_suitable, suitable_recipes, recipe_options,
                            search_recipes)
from exchange_list import ALL_GROUPS, EXCHANGES, EXCHANGE_FOODS, SOURCE, source_label
from pdf_export import make_diet_pdf
from about import APP_NAME, AUTHOR, AUTHOR_ROLE, LINKEDIN_URL, CONTACT_EMAIL, FEEDBACK_FORM_URL
from ui import (moving_background, close_menu_on_phones, load_css, page_header, result_card, card, card_row, meal_grid, feature_card, bmi_bar_html, exchange_pills,
                meal_card, meal_card_html, details_summary, button, section_title, site_footer)

HERE = os.path.dirname(__file__)
st.set_page_config(page_title=APP_NAME, page_icon=os.path.join(HERE, "assets", "icon.svg"),
                   layout="wide")
load_css(os.path.join(HERE, "style.css"))
moving_background()   # soft food icons floating behind every page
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
    # Height unit and the feet / inches boxes are kept the same way
    for key in ("height_unit", "ft", "inch"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]


def clean_url():
    """Your details stay in memory while you move between pages, but are NOT put in the
    web address, so a shared link never carries anyone's weight, height, age or gender.
    Old links that still have them (?w=..&h=..) are read once, then removed."""
    for short in URL_KEYS.values():
        if short in st.query_params:
            del st.query_params[short]


def show_steps(title, lines):
    """The working of a calculation, line by line, always visible."""
    rows = "".join(f'<div class="step"><span class="step-no">{i}</span>{line}</div>'
                   for i, line in enumerate(lines, 1))
    st.markdown(f'<div class="steps"><div class="steps-title">🧮 {title}</div>{rows}</div>',
                unsafe_allow_html=True)


def details():
    """Returns (weight, height, age, gender)."""
    s = st.session_state
    return s["weight"], s["height"], s["age"], s["gender"]


def details_box():
    """Your details, always open at the top of each adult page (works on phones too).
    Returns True if the values look possible, otherwise shows the problems and returns False."""
    with st.container(border=True, key="details"):
        st.markdown('<div class="box-title">👤 Your details</div>', unsafe_allow_html=True)
        unit = st.radio("Height in", ["cm", "feet + inches"], horizontal=True, key="height_unit")
        # No min/max on the boxes: every value reaches our own check below, which shows
        # a clear red message (the browser's own message only shows on hover).
        if unit == "cm":
            c1, c2, c3, c4 = st.columns(4)
            c2.number_input("Height (cm)", step=0.5, key="height")
        else:
            if "ft" not in st.session_state:          # start from the height in cm
                st.session_state["ft"], st.session_state["inch"] = cm_to_feet_inches(st.session_state["height"])
                st.session_state["ft"] = min(max(st.session_state["ft"], 4), 7)
            c1, c2a, c2b, c3, c4 = st.columns([1, 0.5, 0.5, 1, 1])
            feet = c2a.selectbox("Feet", [4, 5, 6, 7], key="ft")
            inches = c2b.selectbox("Inches", list(range(12)), key="inch")
            st.session_state["height"] = feet_inches_to_cm(feet, inches)   # the maths uses cm
        c1.number_input("Weight (kg)", step=0.5, key="weight")
        c3.number_input("Age (years)", step=1, key="age",
                        help="These tools are for adults. For children 0 to 5 years use Child Growth.")
        c4.selectbox("Gender", ["Male", "Female"], key="gender")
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

    tags = ["WHO growth data", "Mifflin-St Jeor", "Harris-Benedict", "Devine formula", "Exchange lists",
            f"{n_foods} desi foods", f"{len(RECIPES)} recipes"]
    st.markdown(f'<div class="strip">{"".join(f"<span>{t}</span>" for t in tags)}</div>',
                unsafe_allow_html=True)

    # ---- 2. How it works: 3 numbered steps ----
    section_title("How", "SmartDietPK", "works")
    steps = [("01", "📝", "Enter your details", "Weight, height, age and gender. Type them once, every tool uses them."),
             ("02", "🧮", "Pick a tool", "BMI, calories, protein, child growth, foods or recipes."),
             ("03", "🍽️", "Get 6 meals", "Calories shared over 6 meals, each with its target and recipe ideas."),
             ("04", "📄", "Download the PDF", "A clean Pakistani diet chart to print or share.")]
    for col, (num, icon, title, text) in zip(st.columns(4), steps):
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

    cutoffs = [upper for upper, _ in BMI_STANDARDS[standard][:3]]
    scale = (f'<div class="result-card accent-orange"><div class="label">Where you are on the scale</div>'
             f'{bmi_bar_html(bmi, cutoffs)}<div class="hint">{standard}: underweight under {cutoffs[0]}, '
             f'normal {cutoffs[0]} to {cutoffs[1] - 0.1:g}, overweight {cutoffs[1]:g} to {cutoffs[2] - 0.1:g}, '
             f'obese {cutoffs[2]:g}+. For adults 18+ only.</div></div>')
    card_row([card("Your BMI", bmi, "kg/m²", category, hint=f"Healthy weight: {low} to {high} kg"), scale],
             widths="minmax(0, 1fr) minmax(0, 2fr)")
    show_steps("How we got your BMI", bmi_steps(weight, height))


def calories_page():
    page_header("🔥", "Daily Calories", "How much energy your body uses")
    if not details_box():
        return
    weight, height, age, gender = details()
    with st.container(border=True):
        c1, c2 = st.columns(2)
        formula = c1.selectbox("BMR formula", ["Mifflin-St Jeor", "Harris-Benedict"],
                               help="Harris-Benedict is the revised 1984 version.")
        activity = c2.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))

    try:
        bmr = calculate_bmr(weight, height, age, gender, formula)
    except ValueError as e:
        st.error(f"⚠️ {e}")
        return
    tdee = calculate_tdee(bmr, activity)
    card_row([card("BMR (at rest)", bmr, "kcal/day", hint=f"{formula} formula", accent="blue"),
              card("TDEE (with activity)", tdee, "kcal/day", accent="orange",
                   hint=f"BMR × {ACTIVITY_LEVELS[activity]}")])
    show_steps("Step 1: BMR (calories at full rest)", bmr_steps(weight, height, age, gender, formula))
    show_steps("Step 2: TDEE (calories with your activity)", tdee_steps(bmr, activity))


def ideal_page():
    page_header("🎯", "Ideal Body Weight", "A healthy target weight for your height")
    if not details_box():
        return
    weight, height, age, gender = details()
    with st.container(border=True):
        ibw_formula = st.radio("Formula", ["Devine", "Hamwi"], horizontal=True)

    ibw = calculate_ibw(height, gender, ibw_formula)
    low, high = healthy_weight_range(height)
    if ibw is None:
        first = card("Ideal weight", "N/A", "", accent="orange",
                     hint="Devine and Hamwi only work from 5 ft (152 cm). Use the healthy range.")
    else:
        difference = round(weight - ibw, 1)
        first = card("Ideal weight", ibw, "kg", hint=f"{ibw_formula} formula · you are {difference:+} kg from it")
    card_row([first, card("Healthy weight range", f"{low:g}–{high:g}", "kg", accent="blue",
                          hint="Normal BMI with South Asian cut-offs (18.5 to 22.9)")])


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
    card_row([card("Protein per day", protein, "g", accent="red",
                   hint=f"{PROTEIN_NEEDS[group]} g per kg body weight"),
              card("Per meal (3 meals)", round(protein / 3), "g", accent="orange",
                   hint="Split evenly across the day")])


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

    name = "Weight-for-length" if child_age < 24 else "Weight-for-height"
    third = (card(name, "N/A", "", accent="orange", hint="Height is outside the WHO table.") if fz is None
             else card(name, fz, "z", wfh_status(fz), accent="purple"))
    card_row([card("Weight-for-age", wz, "z", weight_status(wz)),
              card("Height-for-age", hz, "z", height_status(hz), accent="blue"), third])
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
        st.markdown('<div class="box-title">🧮 How much did you eat?</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([2, 1, 1])
        names = [food_label(f) for f in results]
        choice = c1.selectbox("Pick a food", names)
        food = results[names.index(choice)]
        piece = piece_text(food)          # e.g. "almond (1.2 g)" or None
        units = ["Grams", f"Pieces ({piece})"] if piece else ["Grams"]
        unit = c2.selectbox("Count by", units, help="Pieces are shown only for foods that come in pieces.")
        by_piece = unit != "Grams"
        amount = c3.number_input("How many pieces" if by_piece else "Amount (g)",
                                 value=1.0 if by_piece else 100.0, step=1.0 if by_piece else 10.0)

    if amount <= 0:
        st.error(f"⚠️ Amount must be more than 0 (you entered {amount:g}).")
        return
    grams = grams_for(food, amount, by_piece)
    if grams > 5000:
        st.error(f"⚠️ That is {grams:g} g. The most is 5000 g.")
        return
    n = nutrients_for(food, grams)
    if by_piece:
        st.caption(f"{amount:g} × {piece} = {grams:g} g. Piece weights are estimates, to be checked.")
    card_row([card("Energy", round(n["kcal"]), "kcal", hint=f"for {grams:g} g"),
              card("Protein", n["protein_g"], "g", accent="red"),
              card("Carbs", n["carbs_g"], "g", accent="amber"),
              card("Fat", n["fat_g"], "g", accent="purple", hint=f"Fibre: {n['fiber_g']} g")])


def recipe_page():
    page_header("🧾", "Recipe Analyzer", "Add the ingredients of a recipe to see its nutrients")
    all_names = [food_label(f) for f in search_foods("")]
    ss = st.session_state
    if "recipe_rows" not in ss:          # a simple chicken pulao to start with
        ss.recipe_rows = [{"Food": "Chicken breast (cooked) (Murgh)", "Grams": 250.0, "Remove": False},
                          {"Food": "White rice (boiled) (Chawal)", "Grams": 400.0, "Remove": False},
                          {"Food": "Onion (Pyaz)", "Grams": 50.0, "Remove": False},
                          {"Food": "Cooking oil (Tail)", "Grams": 20.0, "Remove": False}]
        ss.recipe_version = 0

    # 1) Add an ingredient: pick, type grams, press the big button
    with st.container(border=True, key="add_box"):
        st.markdown('<div class="box-title">➕ Add an ingredient</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([2.2, 1, 1], vertical_alignment="bottom")
        new_food = c1.selectbox("Food", all_names, index=None, placeholder="Type to search, e.g. roti")
        new_grams = c2.number_input("Grams", value=None, step=10.0, placeholder="e.g. 100")
        if c3.button("➕ Add to recipe", type="primary", width="stretch"):
            if new_food and new_grams and new_grams > 0:
                ss.recipe_rows.append({"Food": new_food, "Grams": float(new_grams), "Remove": False})
                ss.recipe_version += 1
                st.rerun()
            else:
                st.error("Pick a food and type its grams first.")

    # 2) The list: change grams in the table, tick "Remove" to take a row out
    with st.container(border=True):
        st.markdown('<div class="box-title">🥘 Your recipe</div>', unsafe_allow_html=True)
        st.caption("Click a number to change it. Tick Remove to take an ingredient out.")
        rows = st.data_editor(
            ss.recipe_rows, key=f"recipe_editor_{ss.recipe_version}", num_rows="fixed",
            hide_index=True, width="stretch",
            column_config={
                "Food": st.column_config.SelectboxColumn("Food", options=all_names, width="large"),
                "Grams": st.column_config.NumberColumn("Grams", step=10, format="%g g"),
                "Remove": st.column_config.CheckboxColumn("Remove", width="small"),
            })
        if any(r.get("Remove") for r in rows):
            ss.recipe_rows = [r for r in rows if not r.get("Remove")]
            ss.recipe_version += 1
            st.rerun()
        ss.recipe_rows = list(rows)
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
    card_row([card("Energy", one["kcal"], "kcal"),
              card("Protein", one["protein_g"], "g", accent="red"),
              card("Carbs", one["carbs_g"], "g", accent="amber"),
              card("Fat", one["fat_g"], "g", accent="purple", hint=f"Fibre: {one['fiber_g']} g")])

    split = result["energy_split"]
    st.caption(f"Whole recipe: {total['kcal']} kcal from {result['total_grams']} g of food. "
               f"Energy from carbs {split['Carbs']}%, protein {split['Protein']}%, fat {split['Fat']}%.")


def exchange_page():
    page_header("📚", "Exchange List", "What one exchange gives, and which foods make one exchange")
    st.info(f"📖 Source: **{SOURCE}**. Pakistani foods that are not in this list come from **USDA FoodData Central** "
            "(the Source column gives each food's FDC ID). Foods marked **To be checked** are never used "
            "in the diet chart.")
    st.markdown("#### What 1 exchange gives")
    rows = [{"Group": g, "Type": v["label"], "Carbs (g)": v["carbs"], "Protein (g)": v["protein"],
             "Fat (g)": v["fat"], "kcal": v["kcal"], "Used in chart": "Yes" if v["used"] else "No",
             "Note": v["note"]} for g, v in ALL_GROUPS.items()]
    st.dataframe(rows, hide_index=True, width="stretch")
    st.markdown("#### Foods: 1 exchange =")
    group = st.selectbox("Group", list(EXCHANGES), key="ex_group")
    rows = [{"Amount": format_amount(r["amount"]),
             "Food": r["singular"] if r["amount"] <= 1 else r["plural"],
             "Meals": ", ".join(r["when"]).replace("main", "lunch/dinner"),
             "Source": source_label(r)}
            for r in EXCHANGE_FOODS if r["group"] == group]
    st.dataframe(rows, hide_index=True, width="stretch")


def contact_page():
    # Banner: the text on the left, the maker on the right
    st.markdown(f'''<div class="page-header contact-head">
        <div class="page-icon">✉️</div>
        <div><h1>Contact us</h1><p>Questions, ideas or feedback about SmartDietPK</p></div>
        <div class="head-maker"><b>{AUTHOR}</b><span>{AUTHOR_ROLE}</span></div>
    </div>''', unsafe_allow_html=True)
    arrow = '<span class="ext" aria-hidden="true">↗</span>'
    cards = [
        ("📝", "Give your feedback", "Tell us what works, what breaks and what to add.",
         f'<a href="{FEEDBACK_FORM_URL}" target="_blank" rel="noopener">Open feedback form {arrow}</a>',
         "Please don't share patient names or private details."),
        ("💼", "LinkedIn", "Connect or send a message.",
         f'<a href="{LINKEDIN_URL}" target="_blank" rel="noopener">Open profile {arrow}</a>', ""),
        ("📧", "Email", "For anything else.",
         f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>', ""),
    ]
    # One grid, so all 3 cards are always the same height
    html = "".join(
        f'<div class="contact-card"><div class="big">{icon}</div><div class="c-title">{title}</div>'
        f'<p>{text}</p>{link}<div class="c-note">{note}</div></div>'
        for icon, title, text, link, note in cards)
    st.markdown(f'<div class="contact-grid">{html}</div>', unsafe_allow_html=True)


PAGE_SIZE = 12     # recipes shown at a time (keeps the page fast on phones)


def recipe_table(r):
    """Every ingredient with its own calories, then the total. Always visible."""
    t = r["total"]
    rows = [{"Ingredient": i["food"], "Grams": round(i["grams"]), "kcal": round(i["kcal"]),
             "Carbs (g)": i["carbs_g"], "Protein (g)": i["protein_g"], "Fat (g)": i["fat_g"]}
            for i in r["ingredients"]]
    rows.append({"Ingredient": "TOTAL", "Grams": r["grams"], "kcal": t["kcal"],
                 "Carbs (g)": t["carbs_g"], "Protein (g)": t["protein_g"], "Fat (g)": t["fat_g"]})
    st.dataframe(rows, hide_index=True, width="stretch")


def library_page():
    page_header("🥗", "Recipe Library", "Ready recipes with calories for the whole dish and for each ingredient")
    st.info(f"📌 {len(RECIPES)} standard home recipes, one serving each, **to be checked** by a dietitian. "
            "Every ingredient is counted (oil, sauce, egg, bread crumbs too). Nutrients come from the Food Database.")
    with st.container(border=True):
        query = st.text_input("Search recipes", placeholder="e.g. chicken, daal, box patties, omelette",
                              key="lib_query")
        c1, c2, c3, c4 = st.columns(4)
        disease = c1.selectbox("Condition", list(DISEASES))
        goal = c2.selectbox("Goal", ["Keep weight", "Lose weight", "Gain weight"])
        meal_type = c3.selectbox("Meal", ["All", "Breakfast", "Main", "Snack"])
        sort = c4.selectbox("Sort by", ["Name", "Calories (low to high)", "Calories (high to low)",
                                        "Protein (high to low)"])
        show_all = st.toggle("Also show recipes that don't suit this condition", value=False)

    recipes = [r for r in search_recipes(RECIPES, query) if meal_type == "All" or meal_type in r["meals"]]
    if not show_all:
        recipes = [r for r in recipes if not why_not_suitable(r, disease, goal)]
    key = {"Name": lambda r: r["name"], "Calories (low to high)": lambda r: r["total"]["kcal"],
           "Calories (high to low)": lambda r: -r["total"]["kcal"],
           "Protein (high to low)": lambda r: -r["total"]["protein_g"]}[sort]
    recipes = sorted(recipes, key=key)

    # Show 12 at a time; start again at 12 when the filters change
    filters = (query, disease, goal, meal_type, sort, show_all)
    if st.session_state.get("lib_filters") != filters:
        st.session_state["lib_filters"], st.session_state["lib_shown"] = filters, PAGE_SIZE
    shown = st.session_state["lib_shown"]
    st.caption(f"{len(recipes)} recipe{'s' if len(recipes) != 1 else ''} found · showing "
               f"{min(shown, len(recipes))}")
    if not recipes:
        st.warning("No recipe matches. Try another word or condition.")
    page_recipes = recipes[:shown]
    for start in range(0, len(page_recipes), 2):
        for col, r in zip(st.columns(2), page_recipes[start:start + 2]):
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
                recipe_table(r)
    if shown < len(recipes):
        if st.button(f"Show {min(PAGE_SIZE, len(recipes) - shown)} more recipes", type="primary",
                     key="lib_more"):
            st.session_state["lib_shown"] = shown + PAGE_SIZE
            st.rerun()


def diet_history_form():
    """The patient's diet history. Kept only while the page is open (not in the web address,
    not saved anywhere). Returns the prefs dictionary for the chart."""
    with st.container(border=True, key="history"):
        st.markdown('<div class="box-title">🗒️ Diet history and food choices</div>', unsafe_allow_html=True)
        st.caption("Kept only on this screen while you use it. Not saved and not in the web address. "
                   "A refresh clears it.")
        st.text_area("Usual day's food (what the patient eats now)", key="h_usual",
                     placeholder="e.g. Breakfast: paratha + chai. Lunch: chawal + daal. Dinner: roti + salan.")
        c1, c2 = st.columns(2)
        likes = c1.multiselect("Likes", list(FOOD_CHOICES), key="h_likes",
                               placeholder="Pick foods the patient likes")
        dislikes = c2.multiselect("Dislikes (left out when possible)", list(FOOD_CHOICES), key="h_dislikes",
                                  placeholder="Pick foods the patient doesn't eat")
        c1, c2 = st.columns(2)
        allergies = c1.multiselect("Allergies (always left out)", list(ALLERGY_WORDS), key="h_allergies",
                                   placeholder="None")
        other = c2.text_input("Other allergies (comma separated)", key="h_other",
                              placeholder="e.g. brinjal, mango")
        c1, c2, c3 = st.columns(3)
        diet_type = c1.selectbox("Diet type", list(DIET_TYPE_WORDS), key="h_diet")
        times = [f"{h}:{m:02d} AM" for h in (6, 7, 8, 9, 10) for m in (0, 30)]
        breakfast = c2.selectbox("Breakfast time", times, index=times.index("8:00 AM"), key="h_breakfast",
                                 help="The other 5 meal times follow from this.")
        budget = c3.selectbox("Budget", ["Low", "Medium", "High"], index=1, key="h_budget",
                              help="Low budget leaves out costly foods like fish and nuts when possible.")
    clash = [f for f in likes if f in dislikes]
    if clash:
        st.info(f"ℹ️ {', '.join(clash)} is in both Likes and Dislikes, so we treat it as disliked.")
    return prefs_from_form(likes, dislikes, allergies, other, diet_type, budget, breakfast)


def meal_recipes(plan, disease, goal, prefs):
    """A ready recipe for each meal. Swap any of them; only recipes that suit the patient are offered,
    closest to that meal's calories first."""
    with st.container(border=True, key="meal_recipes"):
        st.markdown('<div class="box-title">🔄 Ready recipe for each meal (change any)</div>',
                    unsafe_allow_html=True)
        st.caption("Instead of adding up ingredients yourself: pick a ready dish. Only recipes that fit the "
                   "condition, goal, allergies, diet type and dislikes are shown, closest to the meal's "
                   "calories first.")
        rows, used = [], set()
        cols = st.columns(3)
        for n, meal in enumerate(MEAL_SHARES):
            target = plan["meal_targets"][meal]
            options = recipe_options(meal, target, disease, goal, prefs)
            col = cols[n % 3]
            if not options:
                col.selectbox(f"{meal} · target {target} kcal", ["No suitable recipe yet"], disabled=True,
                              key=f"swap_{meal}")
                continue
            names = [r["name"] for r in options]
            label = {r["name"]: f"{r['name']} · {r['total']['kcal']} kcal" for r in options}
            if st.session_state.get(f"swap_{meal}") not in names:
                st.session_state.pop(f"swap_{meal}", None)        # old choice no longer suits: reset
            # Start with the closest recipe not already used for another meal
            first = next((i for i, nm in enumerate(names) if nm not in used), 0)
            pick = col.selectbox(f"{meal} · target {target} kcal", names, index=first,
                                 format_func=label.get, key=f"swap_{meal}")
            used.add(pick)
            r = next(x for x in options if x["name"] == pick)
            diff = r["total"]["kcal"] - target
            rows.append({"Meal": meal, "Recipe": r["name"], "kcal": r["total"]["kcal"], "Target": target,
                         "Difference": f"{diff:+d}",
                         "Ingredients": ", ".join(f"{i['food_roman']} {round(i['grams'])} g"
                                                  for i in r["ingredients"])})
        if rows:
            st.dataframe(rows, hide_index=True, width="stretch")
            total = sum(x["kcal"] for x in rows)
            st.caption(f"These recipes add up to {total} kcal (day target {plan['kcal']} kcal). "
                       "Recipes are standard home amounts, to be checked.")


def amdr_box(disease):
    """Carbs, protein and fat as % of calories. Shows the normal AMDR ranges; the dietitian
    picks the % for this patient. Returns (split, protein_per_kg) or None if the % are wrong."""
    rule = DISEASES[disease]
    start = default_split(disease)
    with st.container(border=True, key="amdr"):
        st.markdown('<div class="box-title">⚖️ Carbs, protein and fat (AMDR)</div>', unsafe_allow_html=True)
        st.caption("Normal ranges for adults (AMDR): carbs 45-65%, protein 10-35%, fat 20-35% of calories. "
                   "It starts at the suggested split for this condition; change it for the patient.")
        if rule.get("protein_per_kg"):
            c1, c2 = st.columns(2)
            fat = c1.number_input("Fat (% of calories)", 10, 50, start["fat"], step=1, key=f"amdr_f_{disease}")
            per_kg = c2.selectbox("Protein (g per kg body weight)", KIDNEY_PROTEIN_STEPS,
                                  index=KIDNEY_PROTEIN_STEPS.index(rule["protein_per_kg"]),
                                  key="amdr_kidney_protein",
                                  help="KDOQI 2020: 0.55-0.6 g/kg; 0.6-0.8 g/kg if the patient also has diabetes.")
            st.caption("Kidney: protein is set by body weight, and carbs fill the rest of the calories.")
            return {"carbs": None, "protein": None, "fat": fat}, per_kg
        c1, c2, c3 = st.columns(3)
        split = {}
        for col, k, name in ((c1, "carbs", "Carbs"), (c2, "protein", "Protein"), (c3, "fat", "Fat")):
            low, high = AMDR[k]
            split[k] = col.number_input(f"{name} % (normal {low}-{high})", 0, 100, start[k], step=1,
                                        key=f"amdr_{k}_{disease}")
        errors, notes = check_split(split, disease)
        st.markdown(f"Total: **{sum(split.values())}%**" + (" ✅" if not errors else " ❌"))
    for e in errors:
        st.error(f"⚠️ {e}")
    for n in notes:
        st.warning(f"ℹ️ {n} Allowed, but check it is right for this patient.")
    return (None, None) if errors else (split, None)


def show_mnt(disease, goal):
    """MNT card for the condition: targets, give more, give less, avoid, add, with guideline links."""
    m = mnt_card(disease, goal)
    def items(lines):
        return "".join(f"<li>{x}</li>" for x in lines) or "<li>Nothing special</li>"
    links = " · ".join(f'<a href="{url}" target="_blank">{title}</a>' for title, url in m["links"])
    avoid = ", ".join(m["avoid"]) or "Nothing special"
    st.markdown(f'''<div class="mnt"><div class="steps-title">🩺 MNT for {disease} (Medical Nutrition Therapy)</div>
      <div class="mnt-grid">
        <div class="mnt-box t"><b>🎯 Main targets</b><ul>{items(m["targets"])}</ul></div>
        <div class="mnt-box g"><b>⬆️ Give more</b><ul>{items(m["more"])}</ul></div>
        <div class="mnt-box l"><b>⬇️ Give less</b><ul>{items(m["less"])}</ul></div>
        <div class="mnt-box a"><b>➕ Add to the diet</b><ul>{items(m["add"])}</ul></div>
      </div>
      <div class="mnt-avoid"><b>🚫 Left out of this chart and its recipes:</b> {avoid}</div>
      <div class="mnt-src">Sources: {links}<br>{OUR_READING} = our own reading of the guideline, not a number taken
      from it. Everything here is to be checked by a dietitian.</div></div>''', unsafe_allow_html=True)


def diet_page():
    page_header("📋", "Diet Chart Generator", "Exchange list method, based on your details and condition")
    if not details_box():
        return
    weight, height, age, gender = details()
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        person_name = c1.text_input("Patient name", placeholder="e.g. Ayesha Faiz") or "Patient"
        disease = c2.selectbox("Condition", conditions_for(gender, age),
                               help="Pregnancy is shown only for women aged 18 to 50. "
                                    "Pick a condition and a weight goal together, e.g. PCOS + Lose weight.")
        # The goal starts from the BMI (South Asian cut-offs): lose if 23+, gain if under 18.5
        bmi = calculate_bmi(weight, height)
        suggested = "Lose weight" if bmi >= 23 else "Gain weight" if bmi < 18.5 else "Keep weight"
        goals = allowed_goals(disease)
        goal = c3.selectbox("Goal", goals, index=goals.index(suggested if suggested in goals else "Keep weight"),
                            help=f"Suggested from BMI {bmi} ({bmi_category(bmi, 'South Asian (WHO Asia)')}). "
                                 "No weight loss in pregnancy or cancer.")
        c1, c2, c3, c4 = st.columns(4)
        activity = c1.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))
        formula = c2.selectbox("BMR formula", ["Mifflin-St Jeor", "Harris-Benedict"],
                               help="Harris-Benedict is the revised 1984 version.")
        if goal == "Keep weight":
            change = GOAL_STEPS[0]
            c3.selectbox("Calories to cut or add", ["None (keep weight)"], disabled=True)
        else:
            word = "cut" if goal == "Lose weight" else "add"
            change = c3.selectbox(f"Calories to {word} a day", GOAL_STEPS,
                                  format_func=lambda k: f"{k} kcal", key="goal_change",
                                  help="Start small (250) and increase later if needed.")
        days = c4.radio("Chart length", [1, 7], horizontal=True, format_func=lambda d: f"{d} day(s)")

    prefs = diet_history_form()
    show_mnt(disease, goal)
    split, protein_per_kg = amdr_box(disease)
    if split is None:
        return                              # % don't add up to 100: fix them first

    # Same calculators as before: BMR -> TDEE -> diet plan
    try:
        bmr = calculate_bmr(weight, height, age, gender, formula)
    except ValueError as e:
        st.error(f"⚠️ {e}")
        return
    tdee = calculate_tdee(bmr, activity)
    if split.get("carbs") is None:          # kidney: only fat was chosen
        split = {**default_split(disease), "fat": split["fat"]}
    plan = make_diet_plan(tdee, goal, disease, days, weight_kg=weight, gender=gender, age=age,
                          change=change, prefs=prefs, split=split, protein_per_kg=protein_per_kg)
    g, t = plan["grams"], plan["totals"]

    # Every step of the maths, so students can follow it
    delta = goal_change(goal, change)
    extra = DISEASES[disease]["extra_kcal"]
    goal_line = f"Goal ({goal.lower()}): TDEE {tdee} {'−' if delta < 0 else '+'} {abs(delta)} kcal"
    if extra:
        goal_line += f" + {extra} kcal for {disease.split(' (')[0].lower()}"
    goal_line += f" = {round(tdee + delta + extra)} kcal"
    if plan["kcal"] != round(tdee + delta + extra):
        goal_line += f" → kept within the safe range: {plan['kcal']} kcal"
    show_steps("How we got your daily calories",
               bmi_steps(weight, height)[-1:] + bmr_steps(weight, height, age, gender, formula)
               + tdee_steps(bmr, activity) + [goal_line] + plan["macro_steps"] +
               [f"Shared over 6 meals: 25 / 15 / 25 / 10 / 20 / 5 % of {plan['kcal']} kcal"])
    for w in plan["warnings"]:
        st.warning(f"⚠️ {w}")

    card_row([card("Calories", plan["kcal"], "kcal", hint=f"Chart gives {t['kcal']} kcal"),
              card("Carbs", g["carbs"], "g", accent="amber", hint=f"Chart gives {t['carbs']} g"),
              card("Protein", g["protein"], "g", accent="red", hint=f"Chart gives {t['protein']} g"),
              card("Fat", g["fat"], "g", accent="purple", hint=f"Chart gives {t['fat']} g")])

    st.markdown("#### Exchanges per day")
    exchange_pills(plan["exchanges"])

    # Each day: all 6 meal cards in time order, same size, always visible
    times = plan.get("times", MEAL_TIMES)
    for day, chart in plan["days"].items():
        st.markdown(f'<div class="day-title">📅 Day {day}</div>', unsafe_allow_html=True)
        cards = []
        for meal, items in chart.items():
            if not items:
                continue
            target = plan["meal_targets"][meal]
            ideas = [(r["name"], r["total"]["kcal"])
                     for r in ideas_for_meal(meal, target, disease, goal, prefs=prefs)]
            cards.append(meal_card_html(meal, times[meal], items, target=target,
                                        actual=meal_kcal(items), share=MEAL_SHARES[meal], ideas=ideas))
        meal_grid(cards)

    meal_recipes(plan, disease, goal, prefs)

    with st.container(border=True, key="tips_box"):
        st.markdown("**💡 Tips for this condition**")
        for tip in plan["tips"]:
            st.markdown(f"- {tip}")
        if plan.get("condition_source"):
            st.caption(f"Guideline: {plan['condition_source']}. The % and food rules here are our own "
                       "reading of it, not copied from it: to be checked by a dietitian.")

    used = []
    if prefs["allergies"] or prefs["other_allergies"]:
        used.append("left out allergy foods (" + ", ".join(prefs["allergies"] + prefs["other_allergies"]) + ")")
    if prefs["diet_type"] != "Non-vegetarian":
        used.append(f"{prefs['diet_type'].split(' (')[0].lower()} foods only")
    if prefs["dislikes"]:
        used.append("skipped disliked foods where possible")
    if prefs["likes"]:
        used.append("put liked foods first")
    if prefs["budget"] == "Low":
        used.append("cheaper foods first")
    if used:
        st.info("🗒️ From the diet history we " + "; ".join(used) + ".")

    person = {"Name": person_name, "Age": f"{age} years", "Gender": gender,
              "Weight": f"{weight:g} kg", "Height": f"{height:g} cm"}
    if prefs["diet_type"] != "Non-vegetarian":
        person["Diet type"] = prefs["diet_type"].split(" (")[0]
    if prefs["allergies"] or prefs["other_allergies"]:
        person["Allergies"] = ", ".join(prefs["allergies"] + prefs["other_allergies"])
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
contact_pg = st.Page(contact_page, title="Contact us", icon="✉️", url_path="contact")
exchange_pg = st.Page(exchange_page, title="Exchange List", icon="📚", url_path="exchange-list")
diet_pg = st.Page(diet_page, title="Diet Chart", icon="📋", url_path="diet-chart")

# The menu sits at the top, like a website. Pages are grouped into small drop-down lists.
page = st.navigation({"Calculators": [bmi_pg, calories_pg, ideal_pg, protein_pg, child_pg],
                      "Food": [food_pg, exchange_pg, library_pg, recipe_pg],
                      "": [home_pg, diet_pg, contact_pg]},
                     position="top")
page.run()
close_menu_on_phones()
clean_url()
site_footer([(home_pg, "Home"), (bmi_pg, "BMI"), (calories_pg, "Calories"),
             (food_pg, "Food Database"), (diet_pg, "Diet Chart")])
