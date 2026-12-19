# recipe.py
# Recipe analyzer: add up the nutrients of all ingredients. Logic only, no Streamlit.
from foods import search_foods, nutrients_for, food_label, NUTRIENTS


def find_food(display_name):
    """Find one food by its display name, e.g. 'Chapati (whole wheat roti) (Roti)'."""
    for food in search_foods(""):
        if food_label(food) == display_name:
            return food
    return None


MAX_GRAMS = 5000


def analyze_recipe(ingredients, servings=1):
    """ingredients = list of (display_name, grams).
    Returns totals for the whole recipe and for one serving, plus a list of rows we skipped."""
    if servings is None or servings < 1 or servings != int(servings):
        raise ValueError("Servings must be a whole number, 1 or more.")
    total = {n: 0 for n in NUTRIENTS}
    total_grams = 0
    skipped = []
    for row_number, (name, grams) in enumerate(ingredients, start=1):
        food = find_food(name) if name else None
        if food is None:
            skipped.append(f"Row {row_number}: no food chosen.")
            continue
        if grams is None or grams != grams:          # empty cell (None or NaN)
            skipped.append(f"Row {row_number} ({name}): grams are missing.")
            continue
        if grams <= 0:
            skipped.append(f"Row {row_number} ({name}): grams must be more than 0.")
            continue
        if grams > MAX_GRAMS:
            skipped.append(f"Row {row_number} ({name}): {grams:g} g is too much (max {MAX_GRAMS} g).")
            continue
        values = nutrients_for(food, grams)
        for n in NUTRIENTS:
            total[n] += values[n]
        total_grams += grams

    total = {n: round(v, 1) for n, v in total.items()}
    total["kcal"] = round(total["kcal"])
    per_serving = {n: round(v / servings, 1) for n, v in total.items()}
    per_serving["kcal"] = round(per_serving["kcal"])
    return {"total": total, "per_serving": per_serving, "total_grams": round(total_grams),
            "energy_split": energy_split(total), "skipped": skipped}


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
