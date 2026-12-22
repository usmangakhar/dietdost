# recipe_library.py
# Ready-made recipes with totals AND a breakdown per ingredient. Logic only, no Streamlit.
#   data/recipes.csv     : recipe, ingredient (English name from foods.csv), grams for ONE serving
#   data/recipe_info.csv : recipe, Roman Urdu name, which meals it fits, checked or not
# Nutrients come from the food database, so fixing a food fixes every recipe that uses it.
# TODO: verify with teacher (all starter recipes are marked "To be checked")
import csv
import os
from foods import search_foods, nutrients_for, NUTRIENTS
from diet_chart import DISEASES, preference_words

DATA = os.path.join(os.path.dirname(__file__), "data")

# Extra words to avoid in RECIPES for each condition (on top of the diet chart's own list)
# TODO: verify with teacher
RECIPE_AVOID = {
    "Diabetes (Type 2)": ["sugar", "cheeni", "jalebi", "rice pudding", "honey", "shehad", "sweet lassi"],
    "Hypertension": ["samosa", "pakora", "nihari", "soy sauce", "ketchup", "cheddar"],
    "Kidney disease (not on dialysis)": ["chanay", "chickpea", "rajma", "lobia", "moongphali", "badam",
                                         "paneer", "lentil", "sweet potato", "shakarkandi"],
    # TODO: verify with teacher (recipe rules for the new conditions)
    "Heart disease (CVD)": ["ghee", "milk (whole)", "whole milk", "paneer", "samosa", "pakora", "nihari"],
    "High cholesterol": ["ghee", "milk (whole)", "whole milk", "paneer", "samosa", "pakora", "nihari"],
    "PCOS": ["sugar", "cheeni", "jalebi", "rice pudding", "honey", "shehad"],
    "Fatty liver (MASLD)": ["ghee", "sugar", "cheeni", "jalebi", "rice pudding", "honey", "samosa", "pakora"],
    "High uric acid (gout)": ["beef", "mutton", "gosht", "kaleji"],
    "Acidity / GERD": ["tomato", "tamatar", "samosa", "pakora", "ghee"],
}
GOAL_AVOID = {"Lose weight": ["paratha", "samosa", "pakora", "jalebi", "ghee", "mayonnaise", "nihari"]}

# Which recipe type fits each of the 6 meals
MEAL_TYPE = {"Breakfast": "Breakfast", "Snack 1": "Snack", "Lunch": "Main",
             "Snack 2": "Snack", "Dinner": "Main", "Snack 3": "Snack"}


def _food_by_name(name_en, _cache={}):
    if not _cache:                                   # read the database once, not once per row
        _cache.update({f["name_en"]: f for f in search_foods("")})
    if name_en in _cache:
        return _cache[name_en]
    raise ValueError(f"'{name_en}' is not in the food database (data/foods.csv).")


def load_recipes():
    """[{"name", "name_roman", "meals": [...], "status", "ingredients": [...], "total": {...}}, ...]"""
    with open(os.path.join(DATA, "recipe_info.csv"), newline="", encoding="utf-8") as f:
        info = {row["recipe"]: row for row in csv.DictReader(f)}
    recipes = {}
    with open(os.path.join(DATA, "recipes.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            food = _food_by_name(row["ingredient"])
            grams = float(row["grams"])
            values = nutrients_for(food, grams)
            recipe = recipes.setdefault(row["recipe"], {"name": row["recipe"], "ingredients": []})
            recipe["ingredients"].append({"food": food["name_en"], "food_roman": food["name_roman"],
                                          "contains": food.get("contains") or "",
                                          "grams": grams, **values})
    result = []
    for name, recipe in recipes.items():
        extra = info.get(name, {})
        total = {n: round(sum(i[n] for i in recipe["ingredients"]), 1) for n in NUTRIENTS}
        total["kcal"] = round(total["kcal"])
        result.append({**recipe, "name_roman": extra.get("name_roman", name),
                       "meals": extra.get("meals", "Main").split(";"),
                       "status": extra.get("status", "To be checked"),
                       "grams": round(sum(i["grams"] for i in recipe["ingredients"])),
                       "total": total})
    return result


RECIPES = load_recipes()


def ingredient_text(ing):
    """All the words we check for one ingredient, including hidden ones
    (e.g. mayonnaise contains egg, bread crumbs contain wheat)."""
    return f"{ing['food']} {ing['food_roman']} {ing.get('contains', '')}".lower()


def why_not_suitable(recipe, disease="Healthy adult", goal="Keep weight", prefs=None):
    """Empty string if the recipe is fine, else the reason, e.g. 'has tamatar (kidney)'.
    prefs = the patient's diet history: allergies and diet type always rule a recipe out,
    and so do foods the patient does not like."""
    words = DISEASES.get(disease, {}).get("avoid", []) + RECIPE_AVOID.get(disease, [])
    never, rather_not, _ = preference_words(prefs)
    for ing in recipe["ingredients"]:
        text = ingredient_text(ing)
        for word in never:
            if word in text:
                return f"has {ing['food_roman'].lower()} (patient's allergy or diet type)"
        for word in rather_not:
            if word in text:
                return f"has {ing['food_roman'].lower()} (patient does not like it or budget)"
        for word in words:
            if word in text:
                return f"has {ing['food_roman'].lower()} (not for {disease.split(' (')[0].lower()})"
        for word in GOAL_AVOID.get(goal, []):
            if word in text:
                return f"has {ing['food_roman'].lower()} (not for weight loss)"
    return ""


def suitable_recipes(disease="Healthy adult", goal="Keep weight", meal_type=None, prefs=None):
    """Recipes that suit this condition and goal (and meal type, and the patient, if given)."""
    return [r for r in RECIPES
            if not why_not_suitable(r, disease, goal, prefs)
            and (meal_type is None or meal_type in r["meals"])]


def ideas_for_meal(meal, kcal_target, disease="Healthy adult", goal="Keep weight", how_many=2,
                   prefs=None):
    """Best recipes for one meal: right type, suitable, calories closest to the meal's target
    (within 35% of it)."""
    options = [r for r in suitable_recipes(disease, goal, MEAL_TYPE[meal], prefs)
               if abs(r["total"]["kcal"] - kcal_target) <= 0.35 * kcal_target]
    options.sort(key=lambda r: abs(r["total"]["kcal"] - kcal_target))
    return options[:how_many]


def good_for(recipe):
    """All conditions this recipe suits (for the Recipe Library tags)."""
    return [d for d in DISEASES if not why_not_suitable(recipe, d)]


def recipe_options(meal, kcal_target, disease="Healthy adult", goal="Keep weight", prefs=None):
    """Every suitable recipe for this meal, closest to the meal's calories first
    (for the 'change recipe' box in the diet chart)."""
    options = suitable_recipes(disease, goal, MEAL_TYPE[meal], prefs)
    return sorted(options, key=lambda r: abs(r["total"]["kcal"] - kcal_target))


def search_recipes(recipes, query):
    """Recipes whose name, Roman Urdu name or any ingredient matches the search words."""
    words = query.lower().split()
    if not words:
        return recipes
    def text(r):
        return " ".join([r["name"], r["name_roman"]] + [ingredient_text(i) for i in r["ingredients"]]).lower()
    return [r for r in recipes if all(w in text(r) for w in words)]
