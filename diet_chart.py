# diet_chart.py
# Diet chart generator using the EXCHANGE LIST method. Logic only, no Streamlit.
# Exchange values and portions come from Awish's list (UCSF Food Exchange Lists, ADA 2008),
# see exchange_list.py. Pakistani foods that are not in that list are marked "to be checked".
# TODO: verify with teacher (disease rules and which groups go in which meal)
import math
from fractions import Fraction

# ---- 1. Exchange lists: read from data/exchange_groups.csv and data/exchange_foods.csv ----
# (see exchange_list.py). To use Awish's UAF list, only those CSV files change.
from exchange_list import EXCHANGES, EXCHANGE_FOODS, foods_for, SOURCE

# Old name kept for other files: {"Milk": [(amount, singular, plural), ...], ...}
EXAMPLES = {}
for _row in EXCHANGE_FOODS:
    EXAMPLES.setdefault(_row["group"], []).append((_row["amount"], _row["singular"], _row["plural"]))

# ---- 2. Disease rules ----
# carbs/protein/fat = % of calories. avoid = words; any example food with these words is left out.
DISEASES = {
    "Healthy adult": {"carbs": 55, "protein": 15, "fat": 30, "extra_kcal": 0, "avoid": [],
                      "tips": ["Eat a variety of foods.", "Drink 8 to 10 glasses of water."]},
    "Diabetes (Type 2)": {
        "source": "ADA Standards of Care in Diabetes 2025 (nutrition therapy)","carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 0,
                      "avoid": ["khajoor", "jam", "honey"],
                      "tips": ["No sugar, sweets, jalebi or sweet drinks.",
                               "Prefer whole wheat roti and brown rice over white rice.",
                               "Eat at fixed times. Do not skip meals."]},
    "Hypertension": {
        "source": "NHLBI DASH eating plan; WHO sodium guideline (under 2 g sodium a day)","carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0, "avoid": [],
                      "tips": ["Keep salt under 1 teaspoon (5 g) a day.",
                               "Avoid achar, papad, chips and processed meat.",
                               "Eat more fruits, vegetables and low-fat dairy (DASH diet)."]},
    "Pregnancy (2nd/3rd trimester)": {
        "source": "IOM / ACOG: about +340 to +450 kcal a day in 2nd and 3rd trimester","carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 350,
                      "avoid": [],
                      "tips": ["Extra ~350 kcal a day. No weight-loss diets in pregnancy.",
                               "Take iron and folic acid as advised by the doctor.",
                               "Include milk or dahi 3 times a day."]},
    "Kidney disease (not on dialysis)": {
        "source": "KDOQI Clinical Practice Guideline for Nutrition in CKD 2020","carbs": None, "protein": None, "fat": 30, "extra_kcal": 0,
                      "protein_per_kg": 0.6,   # KDOQI 2020: 0.55-0.6 g/kg (0.6-0.8 if diabetic)
                      "avoid": ["banana", "kela", "aloo", "tamatar", "khajoor", "almonds", "peanuts",
                                "daal", "palak", "amrood", "kinnow", "bhindi", "orange", "mango",
                                "walnut", "pistachio", "chanay", "rajma", "saag", "matar", "anaar"],
                      "tips": ["Protein is limited to 0.55 to 0.6 g per kg (0.6 to 0.8 if the patient also has "
                               "diabetes); at least half "
                               "should come from milk, egg, chicken or fish.",
                               "Limit salt, and high-potassium foods like banana, aloo, tamatar and palak.",
                               "Limit high-phosphorus foods like cola, nuts, daal and too much dairy."]},
    # ---- Added after Awish's feedback. Each rule follows a published guideline (see "source").
    # TODO: verify with teacher (all rules below are general guidance, to be checked)
    "Heart disease (CVD)": {"carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0,
                      "avoid": ["butter", "makhan", "ghee", "jam", "sugar", "honey", "candy"],
                      "source": "American Heart Association, 2021 Dietary Guidance to Improve Cardiovascular Health",
                      "tips": ["Cook in a little liquid plant oil instead of desi ghee, butter or banaspati.",
                               "Choose whole grains (whole wheat roti, daliya, oats) over white flour and white rice.",
                               "Very little salt, sugar and processed or fried food.",
                               "Fish and skinless chicken instead of red meat most days."]},
    "High cholesterol": {"carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0,
                      "avoid": ["butter", "makhan", "ghee", "candy"],
                      "source": "American Heart Association, 2021 Dietary Guidance to Improve Cardiovascular Health",
                      "tips": ["Replace ghee, butter and fatty meat with small amounts of plant oil.",
                               "More fibre: oats, daal, chanay, vegetables and fruit every day.",
                               "Nuts are fine in small handfuls; no fried snacks."]},
    "PCOS": {"carbs": 45, "protein": 25, "fat": 30, "extra_kcal": 0,
                      "avoid": ["jam", "sugar", "honey", "candy"],
                      "source": "International Evidence-based Guideline for PCOS, 2023",
                      "tips": ["No single 'PCOS diet' is best: a balanced, healthy diet the patient can keep up.",
                               "If weight loss is the goal, a small, steady calorie cut (even 5% weight loss helps).",
                               "Avoid very strict or unbalanced diets.",
                               "Regular activity helps, even without weight loss."]},
    "Hypothyroidism": {"carbs": 55, "protein": 15, "fat": 30, "extra_kcal": 0, "avoid": [],
                      "source": "American Thyroid Association patient guidance (levothyroxine)",
                      "tips": ["Take the thyroid tablet on an empty stomach, 30 to 60 minutes before breakfast.",
                               "Keep calcium or iron tablets 4 hours away from the thyroid tablet.",
                               "A normal balanced diet is fine; no special foods are needed."]},
    "Fatty liver (MASLD)": {"carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 0,
                      "avoid": ["jam", "sugar", "honey", "candy", "butter", "makhan", "ghee"],
                      "source": "EASL-EASD-EASO Clinical Practice Guidelines on MASLD, 2024",
                      "tips": ["Weight loss of 7 to 10% helps the liver most (if overweight).",
                               "A Mediterranean-style diet: vegetables, daal, fish, nuts, plant oil.",
                               "No sugary drinks, sweets or fruit juice; whole fruit is fine.",
                               "No alcohol."]},
    "Anaemia (iron deficiency)": {"carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0, "avoid": [],
                      "source": "NIH Office of Dietary Supplements, Iron fact sheet",
                      "tips": ["Eat iron foods daily: meat, chicken, fish, daal, chanay, palak, saag.",
                               "Add vitamin C (kinnow, amrood, lemon) with meals: it helps iron absorption.",
                               "No tea or coffee within 1 hour of meals: they block iron.",
                               "Take iron tablets only as the doctor advises."]},
    "High uric acid (gout)": {"carbs": 55, "protein": 15, "fat": 30, "extra_kcal": 0,
                      "avoid": ["beef", "mutton", "sugar", "honey", "jam", "candy"],
                      "source": "American College of Rheumatology, 2020 Guideline for the Management of Gout",
                      "tips": ["Limit red meat, organ meat (kaleji, gurda) and large fish portions.",
                               "No sugary drinks and no alcohol.",
                               "Low-fat milk and dahi are fine. Drink plenty of water.",
                               "Losing extra weight reduces flare-ups."]},
    "Acidity / GERD": {"carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0,
                      "avoid": ["orange", "kinnow", "tamatar", "ghee", "butter", "makhan"],
                      "source": "American College of Gastroenterology, 2022 Guideline for GERD",
                      "tips": ["Small meals; finish dinner 2 to 3 hours before lying down.",
                               "Avoid foods that trigger it for this patient (often spicy, fried, citrus, tea).",
                               "Raise the head of the bed if symptoms come at night.",
                               "Losing extra weight helps."]},
    "Cancer (general support)": {"carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 0,
                      "protein_min_per_kg": 1.0, "no_weight_loss": True, "avoid": [],
                      "source": "ESPEN Guidelines on Nutrition in Cancer Patients (protein 1 to 1.5 g/kg)",
                      "tips": ["General support only: the diet must be planned with the oncology team.",
                               "Enough protein (at least 1 g per kg a day) and enough calories to stop weight loss.",
                               "Small, frequent meals if appetite is low.",
                               "Strict food safety: well-cooked food, clean water, washed fruit."]},
}

GOALS = {"Lose weight": -1, "Keep weight": 0, "Gain weight": 1}   # direction only
GOAL_STEPS = [250, 300, 400, 500]    # kcal a day to cut or add; Awish: start small (250)


def allowed_goals(disease):
    """Weight loss or gain is not offered in pregnancy; no weight loss in cancer."""
    if disease.startswith("Pregnancy"):
        return ["Keep weight"]
    if DISEASES[disease].get("no_weight_loss"):
        return ["Keep weight", "Gain weight"]
    return list(GOALS)


def conditions_for(gender, age):
    """Only conditions that make sense for this person (pregnancy: women 18 to 50)."""
    return [d for d in DISEASES
            if not (d.startswith("Pregnancy") and (gender != "Female" or not 18 <= age <= 50))]


# ---- 3. Six meals, each with a fixed share of the day's calories (from Awish's notes) ----
MEAL_SHARES = {"Breakfast": 25, "Snack 1": 15, "Lunch": 25, "Snack 2": 10, "Dinner": 20, "Snack 3": 5}
MEALS = list(MEAL_SHARES)
MEAL_TIMES = {"Breakfast": "8:00 AM", "Snack 1": "11:00 AM", "Lunch": "1:30 PM",
              "Snack 2": "5:00 PM", "Dinner": "8:00 PM", "Snack 3": "10:30 PM"}
MEAL_GAPS_MIN = {"Breakfast": 0, "Snack 1": 180, "Lunch": 330, "Snack 2": 540, "Dinner": 720, "Snack 3": 870}


def meal_times(breakfast="8:00 AM"):
    """All 6 meal times from the patient's breakfast time, keeping the same gaps."""
    t, ampm = breakfast.split(" ")
    h, m = map(int, t.split(":"))
    start = (h % 12 + (12 if ampm == "PM" else 0)) * 60 + m
    out = {}
    for meal, gap in MEAL_GAPS_MIN.items():
        total = (start + gap) % (24 * 60)
        hh, mm = divmod(total, 60)
        out[meal] = f"{(hh - 1) % 12 + 1}:{mm:02d} {'AM' if hh < 12 else 'PM'}"
    return out
# Which exchange groups make sense in each meal
# TODO: verify with teacher (which groups go in which meal)
MEAL_GROUPS = {
    "Breakfast": ["Milk", "Fruit", "Starch", "Meat", "Fat", "Sugar"],
    "Snack 1":   ["Fruit", "Milk", "Starch", "Fat", "Sugar"],
    "Lunch":     ["Vegetable", "Starch", "Lentils", "Meat", "Fat"],
    "Snack 2":   ["Fruit", "Milk", "Starch", "Sugar"],
    "Dinner":    ["Vegetable", "Starch", "Lentils", "Meat", "Fat"],
    "Snack 3":   ["Milk", "Fruit"],          # light, before sleep
}


MIN_KCAL, MAX_KCAL = 1200, 4000    # TODO: verify with teacher (safe limits for a chart)


def goal_change(goal, change=500):
    """-250 for 'Lose weight' with 250, +400 for 'Gain weight' with 400, 0 for 'Keep weight'."""
    if change not in GOAL_STEPS:
        raise ValueError(f"Change must be one of {GOAL_STEPS} kcal.")
    return GOALS[goal] * change


def target_calories(tdee, goal, disease, change=500):
    """Daily calories = TDEE ± chosen change + disease extra, kept between 1200 and 4000."""
    if goal not in allowed_goals(disease):
        raise ValueError(f"'{goal}' is not allowed for {disease}.")
    if tdee <= 0:
        raise ValueError("TDEE must be more than 0.")
    kcal = round(tdee + goal_change(goal, change) + DISEASES[disease]["extra_kcal"])
    return min(max(kcal, MIN_KCAL), MAX_KCAL)


# ---- AMDR: the normal ranges for adults (Institute of Medicine DRI report, 2002/2005) ----
AMDR = {"carbs": (45, 65), "protein": (10, 35), "fat": (20, 35)}
KCAL_PER_G = {"carbs": 4, "protein": 4, "fat": 9}
KIDNEY_PROTEIN_STEPS = [0.55, 0.6, 0.7, 0.8]     # g per kg (KDOQI 2020)


def default_split(disease):
    """The condition's suggested % of calories, e.g. {"carbs": 50, "protein": 20, "fat": 30}."""
    rule = DISEASES[disease]
    return {k: rule[k] for k in ("carbs", "protein", "fat")}


def check_split(split, disease="Healthy adult"):
    """(errors, notes). Errors stop the chart: the 3 must add up to 100.
    Notes: a value outside the normal AMDR range (allowed, but shown)."""
    if DISEASES[disease].get("protein_per_kg"):
        return [], []                                # kidney: only fat is chosen, the rest follows
    errors, notes = [], []
    total = sum(split.values())
    if total != 100:
        errors.append(f"Carbs + protein + fat = {total}%. They must add up to 100%.")
    for k, (low, high) in AMDR.items():
        if not low <= split[k] <= high:
            notes.append(f"{k.title()} {split[k]}% is outside the normal range ({low} to {high}%).")
    return errors, notes


def macro_grams(kcal, disease, weight_kg=None, split=None, protein_per_kg=None):
    """Turn calorie % into grams (carbs and protein 4 kcal/g, fat 9 kcal/g).
    split = the % chosen by the dietitian (default: the condition's own split).
    Kidney: protein comes from body weight (g/kg), carbs fill the rest."""
    rule = DISEASES[disease]
    split = split or default_split(disease)
    fat = round(kcal * split["fat"] / 100 / 9)
    if rule.get("protein_per_kg"):
        if weight_kg is None:
            raise ValueError("Body weight is needed for the kidney diet.")
        per_kg = protein_per_kg or rule["protein_per_kg"]
        if per_kg not in KIDNEY_PROTEIN_STEPS:
            raise ValueError(f"Kidney protein must be one of {KIDNEY_PROTEIN_STEPS} g/kg.")
        protein = round(weight_kg * per_kg)
        carbs = round((kcal - protein * 4 - fat * 9) / 4)
        return {"carbs": carbs, "protein": protein, "fat": fat}
    errors, _ = check_split(split, disease)
    if errors:
        raise ValueError(errors[0])
    protein = round(kcal * split["protein"] / 100 / 4)
    carbs = round(kcal * split["carbs"] / 100 / 4)
    if rule.get("protein_min_per_kg") and weight_kg:
        need = round(weight_kg * rule["protein_min_per_kg"])
        if protein < need:                      # take the extra protein calories from carbs
            carbs -= need - protein
            protein = need
    return {"carbs": carbs, "protein": protein, "fat": fat}


def macro_steps(kcal, grams, disease, split=None, weight_kg=None, protein_per_kg=None):
    """The working from % to grams, line by line (like the BMI and BMR steps)."""
    rule = DISEASES[disease]
    split = split or default_split(disease)
    if rule.get("protein_per_kg"):
        per_kg = protein_per_kg or rule["protein_per_kg"]
        fat_kcal = kcal * split["fat"] / 100
        return [f"Fat: {kcal} × {split['fat']}% = {fat_kcal:.0f} kcal ÷ 9 = {grams['fat']} g",
                f"Protein (kidney, by body weight): {weight_kg:g} kg × {per_kg} g/kg = {grams['protein']} g "
                f"= {grams['protein'] * 4} kcal",
                f"Carbs fill the rest: ({kcal} − {grams['protein'] * 4} − {grams['fat'] * 9}) ÷ 4 = "
                f"{grams['carbs']} g"]
    lines = []
    for k, name in (("carbs", "Carbs"), ("protein", "Protein"), ("fat", "Fat")):
        part = kcal * split[k] / 100
        lines.append(f"{name}: {kcal} × {split[k]}% = {part:.0f} kcal ÷ {KCAL_PER_G[k]} = "
                     f"{round(part / KCAL_PER_G[k])} g")
    if grams["protein"] != round(kcal * split["protein"] / 100 / 4):
        lines.append(f"Protein raised to the minimum for this condition: {grams['protein']} g "
                     f"(carbs lowered to {grams['carbs']} g)")
    return lines


def _sum(ex, nutrient):
    total = round(sum(n * EXCHANGES[g][nutrient] for g, n in ex.items()), 1)
    return int(total) if total == int(total) else total     # 254.0 -> 254


def calculate_exchanges(grams, disease="Healthy adult", kcal=None):
    """Classic exchange method:
    1) fix milk, vegetable and fruit, 2) starch fills the remaining carbs,
    3) meat fills the remaining protein, 4) fat fills the remaining fat."""
    if disease.startswith("Kidney"):
        return kidney_exchanges(grams, kcal)
    # Bigger diets get more milk, vegetables and fruit too (not only more roti)
    extra = max((kcal or 2000) - 2000, 0)
    ex = {"Milk": 2 + int(extra // 1000), "Vegetable": 4 + int(extra // 500),
          "Fruit": 3 + int(extra // 700)}
    if disease.startswith("Pregnancy"):
        ex["Milk"] = 3                                 # more calcium
    # Daal is a daily Pakistani food: 1 serving of beans/lentils (2 for big diets).
    # In the list it counts as 1 starch + 1 lean meat, so starch and meat below get less.
    ex["Lentils"] = 2 if (kcal or 2000) >= 2600 else 1
    ex["Starch"] = max(round((grams["carbs"] - _sum(ex, "carbs")) / EXCHANGES["Starch"]["carbs"]), 0)
    ex["Meat"] = max(round((grams["protein"] - _sum(ex, "protein")) / EXCHANGES["Meat"]["protein"]), 0)
    ex["Fat"] = max(round((grams["fat"] - _sum(ex, "fat")) / EXCHANGES["Fat"]["fat"]), 0)
    # Rounding can leave the chart a little short: add starch until it reaches the target
    while kcal and _sum(ex, "kcal") < max(kcal - 40, MIN_KCAL):
        ex["Starch"] += 1
    return ex


def kidney_exchanges(grams, kcal):
    """Kidney diet: PROTEIN decides everything.
    1) at least half the protein from milk + meat (high quality),
    2) starch only up to the protein that is left,
    3) energy is topped up with low-protein foods: sugar group (max 4) and fat (max 35% of kcal)."""
    protein = grams["protein"]
    ex = {"Milk": 1, "Vegetable": 3, "Fruit": 2}       # less phosphorus and potassium
    high_quality_needed = protein / 2 - ex["Milk"] * EXCHANGES["Milk"]["protein"]
    ex["Meat"] = max(math.ceil(high_quality_needed / EXCHANGES["Meat"]["protein"]), 1)
    ex["Starch"] = max(math.floor((protein - _sum(ex, "protein")) / EXCHANGES["Starch"]["protein"]), 0)
    ex["Sugar"] = min(max(round((grams["carbs"] - _sum(ex, "carbs")) / EXCHANGES["Sugar"]["carbs"]), 0), 4)
    target_kcal = kcal if kcal else protein * 4 + grams["carbs"] * 4 + grams["fat"] * 9
    max_fat_g = target_kcal * 0.35 / 9
    fat_by_kcal = (target_kcal - _sum(ex, "kcal")) / EXCHANGES["Fat"]["kcal"]
    fat_by_limit = (max_fat_g - _sum(ex, "fat")) / EXCHANGES["Fat"]["fat"]
    ex["Fat"] = max(math.floor(min(fat_by_kcal, fat_by_limit)), 0)
    return ex


def meal_targets(kcal):
    """{"Breakfast": 450, ...}: each meal's share of the day's calories."""
    return {meal: round(kcal * share / 100) for meal, share in MEAL_SHARES.items()}


MAIN_MEALS = ["Breakfast", "Lunch", "Dinner"]


def _plan_cost(result, targets, exchanges):
    """How far a meal plan is from what we want. Lower is better.
    - each meal's calories far from its target (as a share, so small snacks count too)
    - a main meal with no starch, or lunch/dinner with no meat (when there is enough meat)
    - too much of one group in one meal"""
    cost = 0
    for meal in MEALS:
        kcal = sum(n * EXCHANGES[g]["kcal"] for g, n in result[meal].items())
        cost += ((kcal - targets[meal]) / targets[meal]) ** 2
        # very big piles of one group in one meal are hard to eat: spread them a little
        cost += 0.01 * sum(max(n - 3, 0) ** 2 for n in result[meal].values())
    for meal in MAIN_MEALS:
        if exchanges.get("Starch", 0) >= 3 and not result[meal].get("Starch"):
            cost += 0.5
    for meal in ["Lunch", "Dinner"]:
        if exchanges.get("Meat", 0) >= 2 and not result[meal].get("Meat"):
            cost += 0.5
    return cost


def split_into_meals(exchanges, kcal):
    """Share the day's exchanges across the 6 meals so each meal gets close to its
    calorie target. Step 1: a quick first plan. Step 2: keep moving one exchange to
    another meal while that makes the plan better. Returns {meal: {group: count}}."""
    targets = meal_targets(kcal)
    result = {meal: {} for meal in MEALS}
    # Step 1: each exchange goes to the allowed meal that is furthest below its target
    for group in sorted((g for g, n in exchanges.items() for _ in range(n)),
                        key=lambda g: -EXCHANGES[g]["kcal"]):
        options = [m for m in MEALS if group in MEAL_GROUPS[m]]
        best = max(options, key=lambda m: targets[m] - sum(
            n * EXCHANGES[g]["kcal"] for g, n in result[m].items()))
        result[best][group] = result[best].get(group, 0) + 1
    # Step 2: improve by moving one exchange at a time
    cost = _plan_cost(result, targets, exchanges)
    improved = True
    while improved:
        improved = False
        for source in MEALS:
            for group in list(result[source]):
                for dest in MEALS:
                    if dest == source or group not in MEAL_GROUPS[dest] or not result[source].get(group):
                        continue
                    result[source][group] -= 1
                    result[dest][group] = result[dest].get(group, 0) + 1
                    new_cost = _plan_cost(result, targets, exchanges)
                    if new_cost < cost - 1e-9:
                        cost, improved = new_cost, True
                    else:                                    # undo
                        result[dest][group] -= 1
                        result[source][group] += 1
        for meal in MEALS:                                   # remove zeros
            result[meal] = {g: n for g, n in result[meal].items() if n}
    return result


def format_amount(x):
    """2 -> '2', 0.5 -> '1/2', 1.5 -> '1 1/2', 2/3 -> '2/3'."""
    f = Fraction(x).limit_denominator(4)
    whole, part = divmod(f, 1)
    if part == 0:
        return str(int(whole))
    text = f"{part.numerator}/{part.denominator}"
    return f"{int(whole)} {text}" if whole else text


def portion_text(group, count, example):
    """e.g. ('Starch', 4, (1, 'small roti (30 g)', 'small roti (30 g each)')) -> '4 small roti (30 g each)'"""
    amount, singular, plural = example
    total = Fraction(amount).limit_denominator(4) * count if not isinstance(amount, int) or amount < 5 \
        else amount * count
    word = singular if total <= 1 else plural
    return f"{format_amount(total)} {word}"


ALLERGY_WORDS = {
    "Milk / dairy": ["milk", "doodh", "dahi", "yogurt", "chaach", "lassi", "cottage cheese", "paneer",
                     "butter", "makhan", "ghee", "cheese"],
    "Egg": ["egg"],
    "Tree nuts": ["almond", "badam", "walnut", "akhrot", "pistachio", "pista", "cashew"],
    "Peanuts": ["peanut", "moongphali"],
    "Fish": ["fish", "machli", "prawn"],
    "Wheat / gluten": ["chapatti", "chapati", "roti", "bread", "naan", "daliya", "bulgur", "crackers", "oats",
                       "paratha", "wheat"],
}
DIET_TYPE_WORDS = {
    "Non-vegetarian": [],
    "Eggetarian (eggs, no meat)": ["chicken", "fish", "mutton", "beef", "gosht", "murgh", "machli"],
    "Vegetarian (no meat, no eggs)": ["chicken", "fish", "mutton", "beef", "gosht", "murgh", "machli", "egg"],
}
LOW_BUDGET_WORDS = ["fish", "almond", "pistachio", "walnut", "cottage cheese"]   # costly in Pakistan


def preference_words(prefs):
    """prefs (from the diet history form) -> (never, rather_not, liked) lists of words.
    never: allergies and diet type (always respected). rather_not: dislikes and budget."""
    prefs = prefs or {}
    never = [w for a in prefs.get("allergies", []) for w in ALLERGY_WORDS.get(a, [])]
    never += DIET_TYPE_WORDS.get(prefs.get("diet_type", "Non-vegetarian"), [])
    never += [w.strip().lower() for w in prefs.get("other_allergies", []) if w.strip()]
    rather_not = [w.lower() for w in prefs.get("dislikes", [])]
    if prefs.get("budget") == "Low":
        rather_not += LOW_BUDGET_WORDS
    liked = [w.lower() for w in prefs.get("likes", [])]
    return never, rather_not, liked


def _has(text, words):
    text = text.lower()
    return any(w in text for w in words)


def examples_for(group, meal, disease, prefs=None):
    """Example foods for a group. Never a food from the condition's avoid list or the
    patient's allergies / diet type. Dislikes and budget are skipped when possible.
    Liked foods come first. Returns [] if no safe food is left."""
    never, rather_not, liked = preference_words(prefs)
    never = never + DISEASES[disease]["avoid"]
    def safe(options):
        return [e for e in options if not _has(e[1], never)]
    def best(options):
        good = [e for e in safe(options) if not _has(e[1], rather_not)]
        return good or safe(options)
    options = best(foods_for(group, meal)) or best(foods_for(group))
    favourites = [e for e in options if _has(e[1], liked)]
    return favourites or options


GROUP_ORDER = ["Milk", "Starch", "Lentils", "Meat", "Vegetable", "Fruit", "Fat", "Sugar"]


def build_chart(exchanges, day=1, disease="Healthy adult", kcal=None, prefs=None):
    """Returns {meal: [ {"count": 4, "group": "Starch", "portion": "4 small roti (30 g each)"}, ... ]}
    `day` (1-7) changes the example foods so each day looks different."""
    per_meal = split_into_meals(exchanges, kcal or _sum(exchanges, "kcal"))
    chart = {}
    for i, meal in enumerate(MEALS):
        items = []
        for group in sorted(per_meal[meal], key=GROUP_ORDER.index):
            n = per_meal[meal][group]
            options = examples_for(group, meal, disease, prefs)
            example = options[(day + i) % len(options)]
            items.append({"count": n, "group": group, "portion": portion_text(group, n, example)})
        chart[meal] = items
    return chart


def meal_kcal(items):
    """Calories of one meal from its exchanges."""
    return round(sum(it["count"] * EXCHANGES[it["group"]]["kcal"] for it in items))


def item_text(item):
    """One chart item as plain text, e.g. '4 Starch: eat 4 small roti (30 g each)'."""
    return f"{item['count']} {item['group']}: eat {item['portion']}"


def chart_totals(exchanges):
    """Check: what the exchanges really give in carbs, protein, fat and kcal."""
    return {k: _sum(exchanges, k) for k in ["carbs", "protein", "fat", "kcal"]}


MAX_LENTILS = 4    # servings of daal/chanay a day (1/2 cup each)  TODO: verify with teacher


def make_diet_plan(tdee, goal, disease, days=1, weight_kg=None, gender=None, age=None,
                   change=500, prefs=None, split=None, protein_per_kg=None):
    """Everything the app (or FastAPI later) needs, in one dictionary.
    If gender and age are given, the condition is checked against them.
    change = kcal a day to cut or add for the goal. prefs = the patient's diet history."""
    if gender is not None and age is not None and disease not in conditions_for(gender, age):
        raise ValueError(f"'{disease}' does not fit a {age}-year-old {gender.lower()}.")
    kcal = target_calories(tdee, goal, disease, change)
    wanted = round(tdee + goal_change(goal, change) + DISEASES[disease]["extra_kcal"])
    grams = macro_grams(kcal, disease, weight_kg, split, protein_per_kg)
    exchanges = calculate_exchanges(grams, disease, kcal)
    warnings = []
    def has_food(group):
        return any(examples_for(group, m, disease, prefs) for m in MEALS)
    # Vegetarian (or allergies) with no safe meat: daal/chanay give the protein instead.
    # In the list 1 Lentils = about 1 Starch + 1 lean Meat, so starch goes down by the same number.
    if exchanges.get("Meat") and not has_food("Meat") and has_food("Lentils") \
            and not disease.startswith("Kidney"):
        n = min(exchanges["Meat"], max(MAX_LENTILS - exchanges.get("Lentils", 0), 0))
        exchanges["Lentils"] = exchanges.get("Lentils", 0) + n
        exchanges["Starch"] = max(exchanges.get("Starch", 0) - n, 0)
        exchanges["Meat"] -= n
        warnings.append(f"No meat for this patient: {n} Meat exchange(s) changed to beans, daal or chanay "
                        f"(at most {MAX_LENTILS} a day, about 2 cups).")
    # Allergies / diet type can rule out a whole group (e.g. milk allergy -> no Milk foods)
    for group in list(exchanges):
        if exchanges[group] and not has_food(group):
            warnings.append(f"No safe {group} foods for this patient (allergy or diet type): "
                            f"{exchanges[group]} {group} exchange(s) left out. A dietitian should "
                            "replace them (e.g. other calcium or protein sources).")
            exchanges[group] = 0
    # Groups taken out leave calories missing: fill them with starch again (not for kidney:
    # there protein decides the starch). Stop once the plan is close to the target.
    if not disease.startswith("Kidney") and has_food("Starch"):
        while _sum(exchanges, "kcal") < kcal - 40 and exchanges.get("Starch", 0) < 20:
            exchanges["Starch"] = exchanges.get("Starch", 0) + 1
    exchanges = {g: n for g, n in exchanges.items() if n}
    totals = chart_totals(exchanges)
    if wanted < MIN_KCAL:
        warnings.append(f"Calculated need was {wanted} kcal. The chart uses the safe minimum of "
                        f"{MIN_KCAL} kcal instead.")
    if wanted > MAX_KCAL:
        warnings.append(f"Calculated need was {wanted} kcal. The chart is capped at {MAX_KCAL} kcal; "
                        "very high needs should be planned by a dietitian.")
    if totals["kcal"] < kcal * 0.9:
        warnings.append(f"The chart gives {totals['kcal']} kcal, less than the {kcal} kcal target. "
                        "Food limits (condition, allergies or diet type) keep it lower; a dietitian may add more "
                        "suitable foods.")
    return {
        "warnings": warnings,
        "kcal": kcal,
        "grams": grams,
        "split": split or default_split(disease),
        "macro_steps": macro_steps(kcal, grams, disease, split, weight_kg, protein_per_kg),
        "exchanges": exchanges,
        "totals": totals,
        "days": {d: build_chart(exchanges, d, disease, kcal, prefs) for d in range(1, days + 1)},
        "times": meal_times((prefs or {}).get("breakfast_time", "8:00 AM")),
        "change": goal_change(goal, change),
        "meal_targets": meal_targets(kcal),
        "tips": DISEASES[disease]["tips"] + ["Milk and yogurt in this chart are low-fat (the list's best "
                                              "choice). Meat is lean and skinless."],
        "source": SOURCE,
        "condition_source": DISEASES[disease].get("source", ""),
        "disease": disease,
        "goal": goal,
    }


# ---- Food choices for the diet history form: label -> word we look for in food names ----
FOOD_CHOICES = {
    "Roti / chapatti": "roti", "Bread": "bread", "Rice (chawal)": "rice", "Naan": "naan",
    "Aloo (potato)": "aloo", "Oats / daliya": "oats", "Daal": "daal", "Chanay": "chanay",
    "Rajma / lobia": "rajma", "Doodh (milk)": "milk", "Dahi (yogurt)": "dahi", "Lassi": "lassi",
    "Anda (egg)": "egg", "Murgh (chicken)": "chicken", "Machli (fish)": "fish",
    "Mutton": "mutton", "Beef": "beef", "Bhindi": "bhindi", "Palak / saag": "palak",
    "Gobhi": "gobhi", "Lauki": "lauki", "Baingan": "baingan", "Kheera / salad": "kheera",
    "Saib (apple)": "apple", "Kela (banana)": "banana", "Aam (mango)": "mango",
    "Amrood (guava)": "amrood", "Kinnow / orange": "kinnow", "Khajoor (dates)": "khajoor",
    "Badam (almonds)": "almond", "Moongphali (peanuts)": "peanut", "Desi ghee": "ghee",
}


def prefs_from_form(likes=(), dislikes=(), allergies=(), other_allergies="", diet_type="Non-vegetarian",
                    budget="Medium", breakfast_time="8:00 AM"):
    """Turn the form's choices into the prefs dictionary the chart uses.
    A food that is both liked and disliked counts as disliked."""
    like_words = [FOOD_CHOICES[f] for f in likes if f not in dislikes]
    return {"likes": like_words, "dislikes": [FOOD_CHOICES[f] for f in dislikes],
            "allergies": list(allergies),
            "other_allergies": [w for w in other_allergies.split(",") if w.strip()],
            "diet_type": diet_type, "budget": budget, "breakfast_time": breakfast_time}
