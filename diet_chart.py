# diet_chart.py
# Diet chart generator using the EXCHANGE LIST method. Logic only, no Streamlit.
# TODO: verify with teacher (exchange values, disease rules, food lists and meal split
#       are textbook estimates)
import math
from fractions import Fraction

# ---- 1. Exchange lists: what ONE exchange gives ----
EXCHANGES = {
    #              carbs(g) protein(g) fat(g) kcal
    "Milk":       {"carbs": 12, "protein": 8, "fat": 5, "kcal": 120},   # low-fat milk
    "Vegetable":  {"carbs": 5,  "protein": 2, "fat": 0, "kcal": 25},
    "Fruit":      {"carbs": 15, "protein": 0, "fat": 0, "kcal": 60},
    "Starch":     {"carbs": 15, "protein": 3, "fat": 1, "kcal": 80},
    "Meat":       {"carbs": 0,  "protein": 7, "fat": 5, "kcal": 75},    # medium-fat
    "Fat":        {"carbs": 0,  "protein": 0, "fat": 5, "kcal": 45},
    "Sugar":      {"carbs": 15, "protein": 0, "fat": 0, "kcal": 60},    # kidney diet only
}

# What ONE exchange looks like: (amount, singular, plural). Rotates by day for 7-day charts.
EXAMPLES = {
    "Milk":      [(1, "cup milk (240 ml)", "cups milk (240 ml each)"), (1, "cup dahi", "cups dahi"),
                  (1, "cup lassi (no sugar)", "cups lassi (no sugar)")],
    "Vegetable": [(0.5, "cup cooked sabzi", "cups cooked sabzi"),
                  (1, "cup salad (kheera, tamatar)", "cups salad (kheera, tamatar)"),
                  (0.5, "cup cooked palak", "cups cooked palak"),
                  (0.5, "cup cooked bhindi", "cups cooked bhindi"),
                  (0.5, "cup cooked lauki", "cups cooked lauki"),
                  (1, "cup kheera salad", "cups kheera salad"),
                  (0.5, "cup cooked gobhi", "cups cooked gobhi")],
    "Fruit":     [(1, "small apple", "small apples"), (1, "small banana (kela)", "small bananas (kela)"),
                  (1, "small amrood", "small amroods"), (1, "kinnow", "kinnows"),
                  (1, "cup tarbooz", "cups tarbooz"), (2, "khajoor", "khajoor"),
                  (1, "small nashpati (pear)", "small nashpati (pears)")],
    "Starch":    [(1, "small roti (30 g)", "small roti (30 g each)"),
                  (Fraction(1, 3), "cup boiled rice", "cups boiled rice"),
                  (1, "slice bread", "slices bread"), (0.5, "cup cooked daal", "cups cooked daal"),
                  (1, "small boiled aloo", "small boiled aloo")],
    "Breakfast starch": [(1, "small roti (30 g)", "small roti (30 g each)"),
                         (1, "slice bread", "slices bread"),
                         (0.5, "cup daliya (oats)", "cups daliya (oats)")],
    "Meat":      [(30, "g cooked chicken", "g cooked chicken"), (1, "egg", "eggs"),
                  (30, "g fish", "g fish"), (30, "g mutton or beef", "g mutton or beef"),
                  (30, "g paneer", "g paneer")],
    "Fat":       [(1, "tsp oil or ghee", "tsp oil or ghee"), (6, "almonds", "almonds"),
                  (10, "peanuts", "peanuts")],
    # Low-protein energy foods (kidney diet only)
    "Sugar":     [(0.5, "cup cooked sabudana", "cups cooked sabudana"), (1, "tbsp honey", "tbsp honey"),
                  (3, "tsp sugar (in chai or sharbat)", "tsp sugar (in chai or sharbat)"),
                  (1, "tbsp jam", "tbsp jam")],
}

# ---- 2. Disease rules ----
# carbs/protein/fat = % of calories. avoid = words; any example food with these words is left out.
DISEASES = {
    "Healthy adult": {"carbs": 55, "protein": 15, "fat": 30, "extra_kcal": 0, "avoid": [],
                      "tips": ["Eat a variety of foods.", "Drink 8 to 10 glasses of water."]},
    "Diabetes (Type 2)": {"carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 0,
                      "avoid": ["khajoor", "jam", "honey"],
                      "tips": ["No sugar, sweets, jalebi or sweet drinks.",
                               "Prefer whole wheat roti and brown rice over white rice.",
                               "Eat at fixed times. Do not skip meals."]},
    "Hypertension": {"carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0, "avoid": [],
                      "tips": ["Keep salt under 1 teaspoon (5 g) a day.",
                               "Avoid achar, papad, chips and processed meat.",
                               "Eat more fruits, vegetables and low-fat dairy (DASH diet)."]},
    "Pregnancy (2nd/3rd trimester)": {"carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 350,
                      "avoid": [],
                      "tips": ["Extra ~350 kcal a day. No weight-loss diets in pregnancy.",
                               "Take iron and folic acid as advised by the doctor.",
                               "Include milk or dahi 3 times a day."]},
    "Kidney disease (not on dialysis)": {"carbs": None, "protein": None, "fat": 30, "extra_kcal": 0,
                      "protein_per_kg": 0.7,   # middle of 0.6 to 0.8 g/kg
                      "avoid": ["banana", "kela", "aloo", "tamatar", "khajoor", "almonds", "peanuts",
                                "daal", "palak", "amrood", "kinnow", "bhindi"],
                      "tips": ["Protein is limited to about 0.6 to 0.8 g per kg; at least half "
                               "should come from milk, egg, chicken or fish.",
                               "Limit salt, and high-potassium foods like banana, aloo, tamatar and palak.",
                               "Limit high-phosphorus foods like cola, nuts, daal and too much dairy."]},
}

GOALS = {"Lose weight": -500, "Keep weight": 0, "Gain weight": 500}


def allowed_goals(disease):
    """Weight loss or gain is not offered in pregnancy."""
    if disease.startswith("Pregnancy"):
        return ["Keep weight"]
    return list(GOALS)


def conditions_for(gender, age):
    """Only conditions that make sense for this person (pregnancy: women 18 to 50)."""
    return [d for d in DISEASES
            if not (d.startswith("Pregnancy") and (gender != "Female" or not 18 <= age <= 50))]


# ---- 3. Meals and which groups go in each (fractions add up to 1 for each group) ----
MEALS = ["Breakfast", "Mid-morning", "Lunch", "Evening snack", "Dinner"]
MEAL_TIMES = {"Breakfast": "8:00 AM", "Mid-morning": "11:00 AM", "Lunch": "1:30 PM",
              "Evening snack": "5:00 PM", "Dinner": "8:30 PM"}
MEAL_SPLIT = {
    "Milk":      {"Breakfast": 0.5, "Evening snack": 0.5},
    "Vegetable": {"Lunch": 0.5, "Dinner": 0.5},
    "Fruit":     {"Breakfast": 0.3, "Mid-morning": 0.4, "Evening snack": 0.3},
    "Starch":    {"Breakfast": 0.3, "Lunch": 0.35, "Dinner": 0.35},
    "Meat":      {"Breakfast": 0.2, "Lunch": 0.4, "Dinner": 0.4},
    "Fat":       {"Breakfast": 0.3, "Lunch": 0.35, "Dinner": 0.35},
    "Sugar":     {"Breakfast": 0.25, "Mid-morning": 0.25, "Evening snack": 0.25, "Dinner": 0.25},
}


MIN_KCAL, MAX_KCAL = 1200, 4000    # TODO: verify with teacher (safe limits for a chart)


def target_calories(tdee, goal, disease):
    """Daily calories = TDEE + goal change + disease extra, kept between 1200 and 4000."""
    if goal not in allowed_goals(disease):
        raise ValueError(f"'{goal}' is not allowed for {disease}.")
    if tdee <= 0:
        raise ValueError("TDEE must be more than 0.")
    kcal = round(tdee + GOALS[goal] + DISEASES[disease]["extra_kcal"])
    return min(max(kcal, MIN_KCAL), MAX_KCAL)


def macro_grams(kcal, disease, weight_kg=None):
    """Turn calorie % into grams (carbs and protein 4 kcal/g, fat 9 kcal/g).
    Kidney: protein comes from body weight (g/kg), carbs fill the rest."""
    rule = DISEASES[disease]
    fat = round(kcal * rule["fat"] / 100 / 9)
    if rule.get("protein_per_kg"):
        if weight_kg is None:
            raise ValueError("Body weight is needed for the kidney diet.")
        protein = round(weight_kg * rule["protein_per_kg"])
        carbs = round((kcal - protein * 4 - fat * 9) / 4)
        return {"carbs": carbs, "protein": protein, "fat": fat}
    return {"carbs": round(kcal * rule["carbs"] / 100 / 4),
            "protein": round(kcal * rule["protein"] / 100 / 4),
            "fat": fat}


def _sum(ex, nutrient):
    return sum(n * EXCHANGES[g][nutrient] for g, n in ex.items())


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
    ex["Starch"] = max(round((grams["carbs"] - _sum(ex, "carbs")) / 15), 0)
    ex["Meat"] = max(round((grams["protein"] - _sum(ex, "protein")) / 7), 0)
    ex["Fat"] = max(round((grams["fat"] - _sum(ex, "fat")) / 5), 0)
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
    ex["Meat"] = max(math.ceil(high_quality_needed / 7), 1)
    ex["Starch"] = max(math.floor((protein - _sum(ex, "protein")) / 3), 0)
    ex["Sugar"] = min(max(round((grams["carbs"] - _sum(ex, "carbs")) / 15), 0), 4)
    target_kcal = kcal if kcal else protein * 4 + grams["carbs"] * 4 + grams["fat"] * 9
    max_fat_g = target_kcal * 0.35 / 9
    fat_by_kcal = (target_kcal - _sum(ex, "kcal")) / 45
    fat_by_limit = (max_fat_g - _sum(ex, "fat")) / 5
    ex["Fat"] = max(math.floor(min(fat_by_kcal, fat_by_limit)), 0)
    return ex


def split_into_meals(group, count):
    """Share whole exchanges across meals so the total stays the same."""
    raw = {meal: count * part for meal, part in MEAL_SPLIT[group].items()}
    result = {meal: int(v) for meal, v in raw.items()}
    leftover = count - sum(result.values())
    # give leftovers to the meals that lost the most when rounding down
    for meal in sorted(raw, key=lambda m: raw[m] - result[m], reverse=True)[:leftover]:
        result[meal] += 1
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


def examples_for(group, meal, disease):
    """Example foods for a group, without the foods this disease should avoid."""
    key = "Breakfast starch" if group == "Starch" and meal == "Breakfast" else group
    avoid = DISEASES[disease]["avoid"]
    ok = [e for e in EXAMPLES[key] if not any(word in e[1].lower() for word in avoid)]
    return ok or EXAMPLES[key]


def build_chart(exchanges, day=1, disease="Healthy adult"):
    """Returns {meal: [ {"count": 4, "group": "Starch", "portion": "4 small roti (30 g each)"}, ... ]}
    `day` (1-7) changes the example foods so each day looks different."""
    per_group = {g: split_into_meals(g, n) for g, n in exchanges.items()}
    chart = {}
    for i, meal in enumerate(MEALS):
        items = []
        for group, meals in per_group.items():
            n = meals.get(meal, 0)
            if n > 0:
                options = examples_for(group, meal, disease)
                example = options[(day + i) % len(options)]
                items.append({"count": n, "group": group,
                              "portion": portion_text(group, n, example)})
        chart[meal] = items
    return chart


def item_text(item):
    """One chart item as plain text, e.g. '4 Starch: eat 4 small roti (30 g each)'."""
    return f"{item['count']} {item['group']}: eat {item['portion']}"


def chart_totals(exchanges):
    """Check: what the exchanges really give in carbs, protein, fat and kcal."""
    return {k: _sum(exchanges, k) for k in ["carbs", "protein", "fat", "kcal"]}


def make_diet_plan(tdee, goal, disease, days=1, weight_kg=None, gender=None, age=None):
    """Everything the app (or FastAPI later) needs, in one dictionary.
    If gender and age are given, the condition is checked against them."""
    if gender is not None and age is not None and disease not in conditions_for(gender, age):
        raise ValueError(f"'{disease}' does not fit a {age}-year-old {gender.lower()}.")
    kcal = target_calories(tdee, goal, disease)
    wanted = round(tdee + GOALS[goal] + DISEASES[disease]["extra_kcal"])
    grams = macro_grams(kcal, disease, weight_kg)
    exchanges = calculate_exchanges(grams, disease, kcal)
    totals = chart_totals(exchanges)
    warnings = []
    if wanted < MIN_KCAL:
        warnings.append(f"Calculated need was {wanted} kcal. The chart uses the safe minimum of "
                        f"{MIN_KCAL} kcal instead.")
    if wanted > MAX_KCAL:
        warnings.append(f"Calculated need was {wanted} kcal. The chart is capped at {MAX_KCAL} kcal; "
                        "very high needs should be planned by a dietitian.")
    if totals["kcal"] < kcal * 0.9:
        warnings.append(f"The chart gives {totals['kcal']} kcal, less than the {kcal} kcal target. "
                        "Protein limits keep it lower; a dietitian may add more low-protein foods.")
    return {
        "warnings": warnings,
        "kcal": kcal,
        "grams": grams,
        "exchanges": exchanges,
        "totals": totals,
        "days": {d: build_chart(exchanges, d, disease) for d in range(1, days + 1)},
        "tips": DISEASES[disease]["tips"],
        "disease": disease,
        "goal": goal,
    }
