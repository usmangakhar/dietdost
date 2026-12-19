# diet_chart.py
# Diet chart generator using the EXCHANGE LIST method. Logic only, no Streamlit.
# TODO: verify with teacher (exchange values, disease rules and meal split are textbook estimates)

# ---- 1. Exchange lists: what ONE exchange gives ----
EXCHANGES = {
    #              carbs(g) protein(g) fat(g) kcal
    "Milk":       {"carbs": 12, "protein": 8, "fat": 5, "kcal": 120},   # low-fat milk
    "Vegetable":  {"carbs": 5,  "protein": 2, "fat": 0, "kcal": 25},
    "Fruit":      {"carbs": 15, "protein": 0, "fat": 0, "kcal": 60},
    "Starch":     {"carbs": 15, "protein": 3, "fat": 1, "kcal": 80},
    "Meat":       {"carbs": 0,  "protein": 7, "fat": 5, "kcal": 75},    # medium-fat
    "Fat":        {"carbs": 0,  "protein": 0, "fat": 5, "kcal": 45},
}

# What 1 exchange looks like in Pakistani food (rotates by day for a 7-day chart)
EXAMPLES = {
    "Milk":      ["1 cup milk (240 ml)", "1 cup dahi", "1 cup lassi (no sugar)"],
    "Vegetable": ["1/2 cup cooked sabzi", "1 cup salad (kheera, tamatar)", "1/2 cup palak", "1/2 cup bhindi"],
    "Fruit":     ["1 small apple", "1 small banana", "1 small amrood", "1 kinnow", "1 cup tarbooz", "2 khajoor"],
    "Starch":    ["1 small roti (30 g)", "1/3 cup boiled rice", "1 slice bread", "1/2 cup cooked daal",
                  "1 small boiled aloo"],
    "Breakfast starch": ["1 small roti (30 g)", "1 slice bread", "1/2 cup daliya (oats)"],
    "Meat":      ["30 g cooked chicken", "1 egg", "30 g fish", "30 g beef/mutton", "30 g paneer"],
    "Fat":       ["1 tsp oil or ghee", "6 almonds", "10 peanuts"],
}

# ---- 2. Disease rules: % of calories from carbs / protein / fat ----
DISEASES = {
    "Healthy adult": {"carbs": 55, "protein": 15, "fat": 30, "extra_kcal": 0,
                      "tips": ["Eat a variety of foods.", "Drink 8 to 10 glasses of water."]},
    "Diabetes (Type 2)": {"carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 0,
                      "tips": ["No sugar, sweets, jalebi or sweet drinks.",
                               "Prefer whole wheat roti and brown rice over white rice.",
                               "Eat at fixed times. Do not skip meals."]},
    "Hypertension": {"carbs": 55, "protein": 18, "fat": 27, "extra_kcal": 0,
                      "tips": ["Keep salt under 1 teaspoon (5 g) a day.",
                               "Avoid achar, papad, chips and processed meat.",
                               "Eat more fruits, vegetables and low-fat dairy (DASH diet)."]},
    "Pregnancy (2nd/3rd trimester)": {"carbs": 50, "protein": 20, "fat": 30, "extra_kcal": 350,
                      "tips": ["Extra ~350 kcal a day.", "Take iron and folic acid as advised by the doctor.",
                               "Include milk or dahi 3 times a day."]},
    "Kidney disease (not on dialysis)": {"carbs": 60, "protein": 10, "fat": 30, "extra_kcal": 0,
                      "tips": ["Limit protein (about 0.6 to 0.8 g per kg).",
                               "Limit salt, and high-potassium foods like banana, aloo and tamatar.",
                               "Limit high-phosphorus foods like cola, nuts and too much dairy."]},
}

GOALS = {"Lose weight": -500, "Keep weight": 0, "Gain weight": 500}

# ---- 3. Which meals get each group (fractions add up to 1 for each group) ----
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
}


def target_calories(tdee, goal, disease):
    """Daily calories = TDEE + goal change + disease extra (never below 1200)."""
    kcal = tdee + GOALS[goal] + DISEASES[disease]["extra_kcal"]
    return max(round(kcal), 1200)


def macro_grams(kcal, disease):
    """Turn calorie % into grams (carbs and protein 4 kcal/g, fat 9 kcal/g)."""
    rule = DISEASES[disease]
    return {
        "carbs": round(kcal * rule["carbs"] / 100 / 4),
        "protein": round(kcal * rule["protein"] / 100 / 4),
        "fat": round(kcal * rule["fat"] / 100 / 9),
    }


def calculate_exchanges(grams, disease="Healthy adult"):
    """Classic exchange method:
    1) fix milk, vegetable and fruit, 2) starch fills the remaining carbs,
    3) meat fills the remaining protein, 4) fat fills the remaining fat."""
    ex = {"Milk": 2, "Vegetable": 4, "Fruit": 3}
    if disease.startswith("Kidney"):
        ex = {"Milk": 1, "Vegetable": 3, "Fruit": 2}   # less phosphorus and potassium
    if disease.startswith("Pregnancy"):
        ex["Milk"] = 3                                 # more calcium

    used_carbs = sum(ex[g] * EXCHANGES[g]["carbs"] for g in ex)
    ex["Starch"] = max(round((grams["carbs"] - used_carbs) / 15), 0)

    used_protein = sum(ex[g] * EXCHANGES[g]["protein"] for g in ex)
    ex["Meat"] = max(round((grams["protein"] - used_protein) / 7), 0)

    used_fat = sum(ex[g] * EXCHANGES[g]["fat"] for g in ex)
    ex["Fat"] = max(round((grams["fat"] - used_fat) / 5), 0)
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


def build_chart(exchanges, day=1):
    """Returns {meal: [ {"count": 2, "group": "Starch", "example": "1 small roti"}, ... ]}.
    `day` (1-7) changes the example foods so each day looks different."""
    per_group = {g: split_into_meals(g, n) for g, n in exchanges.items()}
    chart = {}
    for i, meal in enumerate(MEALS):
        items = []
        for group, meals in per_group.items():
            n = meals.get(meal, 0)
            if n > 0:
                options = EXAMPLES[group]
                if group == "Starch" and meal == "Breakfast":
                    options = EXAMPLES["Breakfast starch"]   # no rice for breakfast
                example = options[(day + i) % len(options)]
                items.append({"count": n, "group": group, "example": example})
        chart[meal] = items
    return chart


def item_text(item):
    """One chart item as plain text, e.g. '2 Starch (1 = 1 small roti)'."""
    return f"{item['count']} {item['group']} (1 = {item['example']})"


def chart_totals(exchanges):
    """Check: what the exchanges really give in carbs, protein, fat and kcal."""
    total = {"carbs": 0, "protein": 0, "fat": 0, "kcal": 0}
    for group, n in exchanges.items():
        for k in total:
            total[k] += n * EXCHANGES[group][k]
    return total


def make_diet_plan(tdee, goal, disease, days=1):
    """Everything the app (or FastAPI later) needs, in one dictionary."""
    kcal = target_calories(tdee, goal, disease)
    grams = macro_grams(kcal, disease)
    exchanges = calculate_exchanges(grams, disease)
    return {
        "kcal": kcal,
        "grams": grams,
        "exchanges": exchanges,
        "totals": chart_totals(exchanges),
        "days": {d: build_chart(exchanges, d) for d in range(1, days + 1)},
        "tips": DISEASES[disease]["tips"],
        "disease": disease,
        "goal": goal,
    }
