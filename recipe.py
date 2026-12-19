# recipe.py
# Recipe analyzer: add up the nutrients of all ingredients. Logic only, no Streamlit.
from foods import search_foods, nutrients_for, NUTRIENTS


def find_food(display_name):
    """Find one food by its display name, e.g. 'Chapati (whole wheat roti) (Roti)'."""
    for food in search_foods(""):
        if food_label(food) == display_name:
            return food
    return None


def food_label(food):
    """The name we show in dropdowns."""
    return f"{food['name_en']} ({food['name_roman']})"


def analyze_recipe(ingredients, servings=1):
    """ingredients = list of (display_name, grams).
    Returns totals for the whole recipe and for one serving."""
    total = {n: 0 for n in NUTRIENTS}
    total_grams = 0
    for name, grams in ingredients:
        food = find_food(name)
        if food is None or not grams:
            continue                      # skip empty or unknown rows
        values = nutrients_for(food, grams)
        for n in NUTRIENTS:
            total[n] += values[n]
        total_grams += grams

    total = {n: round(v, 1) for n, v in total.items()}
    per_serving = {n: round(v / servings, 1) for n, v in total.items()}
    return {"total": total, "per_serving": per_serving,
            "total_grams": total_grams, "energy_split": energy_split(total)}


def energy_split(values):
    """What % of calories come from carbs, protein and fat (4, 4, 9 kcal per gram)."""
    carbs = values["carbs_g"] * 4
    protein = values["protein_g"] * 4
    fat = values["fat_g"] * 9
    total = carbs + protein + fat
    if total == 0:
        return {"Carbs": 0, "Protein": 0, "Fat": 0}
    return {"Carbs": round(carbs / total * 100),
            "Protein": round(protein / total * 100),
            "Fat": round(fat / total * 100)}
