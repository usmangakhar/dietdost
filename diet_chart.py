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
                                "daal", "palak", "amrood", "kinnow", "bhindi", "orange", "mango",
                                "walnut", "pistachio", "chanay", "rajma", "saag", "matar", "anaar"],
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


# ---- 3. Six meals, each with a fixed share of the day's calories (from Awish's notes) ----
MEAL_SHARES = {"Breakfast": 25, "Snack 1": 15, "Lunch": 25, "Snack 2": 10, "Dinner": 20, "Snack 3": 5}
MEALS = list(MEAL_SHARES)
MEAL_TIMES = {"Breakfast": "8:00 AM", "Snack 1": "11:00 AM", "Lunch": "1:30 PM",
              "Snack 2": "5:00 PM", "Dinner": "8:00 PM", "Snack 3": "10:30 PM"}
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


def examples_for(group, meal, disease):
    """Example foods for a group, without the foods this disease should avoid."""
    avoid = DISEASES[disease]["avoid"]
    def allowed(options):
        return [e for e in options if not any(word in e[1].lower() for word in avoid)]
    # Foods for this meal first; if the condition rules them all out, any food of the group
    # that the condition allows (never a food from its avoid list)
    return allowed(foods_for(group, meal)) or allowed(foods_for(group)) or foods_for(group, meal)


GROUP_ORDER = ["Milk", "Starch", "Lentils", "Meat", "Vegetable", "Fruit", "Fat", "Sugar"]


def build_chart(exchanges, day=1, disease="Healthy adult", kcal=None):
    """Returns {meal: [ {"count": 4, "group": "Starch", "portion": "4 small roti (30 g each)"}, ... ]}
    `day` (1-7) changes the example foods so each day looks different."""
    per_meal = split_into_meals(exchanges, kcal or _sum(exchanges, "kcal"))
    chart = {}
    for i, meal in enumerate(MEALS):
        items = []
        for group in sorted(per_meal[meal], key=GROUP_ORDER.index):
            n = per_meal[meal][group]
            options = examples_for(group, meal, disease)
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
        "days": {d: build_chart(exchanges, d, disease, kcal) for d in range(1, days + 1)},
        "meal_targets": meal_targets(kcal),
        "tips": DISEASES[disease]["tips"] + ["Milk and yogurt in this chart are low-fat (the list's best "
                                              "choice). Meat is lean and skinless."],
        "source": SOURCE,
        "disease": disease,
        "goal": goal,
    }
