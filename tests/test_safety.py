# tests/test_safety.py
# Automated checks for the safety rules, so old bugs cannot come back.
# Run with:  pytest
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))   # import from the project folder

from calculators import (check_body, calculate_bmi, bmi_category, calculate_bmr, calculate_ibw,
                         healthy_weight_range, protein_groups_for, calculate_protein)
from diet_chart import (make_diet_plan, conditions_for, allowed_goals, DISEASES, EXAMPLES,
                        item_text, format_amount)
from growth import child_zscore, weight_for_height_zscore, is_implausible, weight_status
from foods import search_foods, food_label, nutrients_for
from recipe import analyze_recipe

KIDNEY = "Kidney disease (not on dialysis)"
PREGNANCY = "Pregnancy (2nd/3rd trimester)"


# ---------- Critical 1 and 2: kidney diet ----------
def test_kidney_chart_has_no_foods_from_its_avoid_list():
    plan = make_diet_plan(2000, "Keep weight", KIDNEY, days=7, weight_kg=70)
    avoid = DISEASES[KIDNEY]["avoid"]
    for chart in plan["days"].values():
        for items in chart.values():
            for item in items:
                text = item["portion"].lower()
                assert not any(word in text for word in avoid), text


@pytest.mark.parametrize("weight", [45, 60, 70, 90, 110])
@pytest.mark.parametrize("per_kg", [0.55, 0.6, 0.7, 0.8])
def test_kidney_protein_follows_chosen_g_per_kg(weight, per_kg):
    # KDOQI 2020: 0.55-0.6 g/kg (0.6-0.8 with diabetes). Exchanges round, so allow 0.05 g/kg.
    plan = make_diet_plan(2000, "Keep weight", KIDNEY, weight_kg=weight, protein_per_kg=per_kg)
    assert plan["grams"]["protein"] == round(weight * per_kg)                 # target
    assert abs(plan["totals"]["protein"] / weight - per_kg) <= 0.05          # what the chart gives


def test_kidney_default_is_0_6_g_per_kg():
    assert make_diet_plan(2000, "Keep weight", KIDNEY, weight_kg=60)["grams"]["protein"] == 36


def test_kidney_at_least_half_protein_is_high_quality():
    plan = make_diet_plan(2000, "Keep weight", KIDNEY, weight_kg=70)
    ex = plan["exchanges"]
    high_quality = ex["Milk"] * 8 + ex["Meat"] * 7
    assert ex["Meat"] >= 1
    assert high_quality >= plan["totals"]["protein"] / 2


def test_kidney_needs_body_weight():
    with pytest.raises(ValueError):
        make_diet_plan(2000, "Keep weight", KIDNEY)


# ---------- Critical 3 and 4: pregnancy and groups must fit the person ----------
def test_no_weight_loss_or_gain_in_pregnancy():
    assert allowed_goals(PREGNANCY) == ["Keep weight"]
    with pytest.raises(ValueError):
        make_diet_plan(2000, "Lose weight", PREGNANCY, gender="Female", age=28)


def test_pregnancy_only_for_women_18_to_50():
    assert PREGNANCY not in conditions_for("Male", 30)
    assert PREGNANCY not in conditions_for("Female", 55)
    assert PREGNANCY in conditions_for("Female", 28)
    with pytest.raises(ValueError):
        make_diet_plan(2000, "Keep weight", PREGNANCY, gender="Male", age=30)


def test_protein_groups_fit_age_and_gender():
    assert "Pregnancy" not in protein_groups_for("Male", 30)
    assert "Elderly (65+)" not in protein_groups_for("Female", 25)
    assert "Elderly (65+)" in protein_groups_for("Male", 70)
    with pytest.raises(ValueError):
        calculate_protein(60, "Pregnancy", "Male", 30)
    with pytest.raises(ValueError):
        calculate_protein(60, "Elderly (65+)", "Female", 25)


# ---------- Critical 5: adult formulas only for adults ----------
def test_adult_tools_refuse_children():
    with pytest.raises(ValueError):
        calculate_bmr(40, 150, 12, "Male")
    assert check_body(40, 150, age=12)          # a problem is reported


# ---------- High 6 and 7: impossible values ----------
@pytest.mark.parametrize("weight,height", [(300, 50), (1, 250), (60, 30), (500, 170)])
def test_impossible_adult_values_are_flagged(weight, height):
    assert check_body(weight, height)


def test_normal_adult_values_pass():
    assert check_body(60, 165, 25) == []


def test_impossible_child_values_are_flagged():
    z = child_zscore("weight", "Male", 12, 40)
    assert is_implausible("weight", z)
    assert not is_implausible("weight", child_zscore("weight", "Male", 12, 9.6))


# ---------- High 8: WHO adjustment beyond +/-3 ----------
def test_who_adjusted_zscore_below_minus_3():
    z = child_zscore("weight", "Male", 12, 6.5)
    assert -3.56 <= z <= -3.50          # WHO method gives about -3.53 (plain LMS gave -3.57)


def test_who_median_gives_zero():
    assert child_zscore("weight", "Male", 12, 9.6489) == 0.0


# ---------- High 9: weight-for-height exists ----------
def test_weight_for_height_tool():
    assert weight_for_height_zscore("Male", 12, 75, 9.5) is not None
    assert "weight-for-height" in weight_status(2.5)


# ---------- High 10: South Asian BMI cut-offs are the default ----------
def test_south_asian_bmi_is_default():
    assert bmi_category(23.5) == "Overweight"
    assert bmi_category(25.5) == "Obese"
    assert bmi_category(23.5, "International (WHO)") == "Normal"


# ---------- High 11: ideal weight under 5 feet ----------
def test_ibw_not_given_under_152_cm():
    assert calculate_ibw(140, "Female") is None
    low, high = healthy_weight_range(140)
    assert low < high and 18.5 <= low / 1.4 ** 2 <= 23


# ---------- Medium 16: spellings ----------
@pytest.mark.parametrize("query,expected", [("dal", "Daal masoor"), ("daal", "Daal masoor"),
                                            ("aaloo", "Aloo"), ("anday", "Anda"), ("chiken", "Murgh")])
def test_food_search_spellings(query, expected):
    names = [f["name_roman"] for f in search_foods(query)]
    assert expected in names


def test_egg_does_not_match_pomegranate():
    assert sorted(f["name_roman"] for f in search_foods("egg")) == ["Anda", "Kacha anda"]


# ---------- Medium 17: portions are clear ----------
def test_portion_text_multiplies_amount():
    plan = make_diet_plan(2000, "Keep weight", "Healthy adult")
    for items in plan["days"][1].values():
        for item in items:
            assert "1 =" not in item_text(item)
            assert item_text(item).startswith(f"{item['count']} {item['group']}: eat ")
    assert format_amount(4 / 3) == "1 1/3"


# ---------- Medium 18: recipe reports bad rows ----------
def test_recipe_reports_skipped_rows():
    result = analyze_recipe([("Paratha", 100), ("Paratha", None), ("Paratha", 0), (None, 50)])
    assert len(result["skipped"]) == 3
    assert result["total_grams"] == 100


# ---------- Low 20: data and labels ----------
def test_labels_and_rounding():
    paratha = search_foods("paratha")[0]
    assert food_label(paratha) == "Paratha"
    assert isinstance(nutrients_for(paratha, 80)["kcal"], int)
    names = [f["name_en"] for f in search_foods("")]
    assert "Cottage cheese" not in names
    assert not any("lean" in n.lower() for n in names)


# ---------- New 21: no negative or silly results ----------
def test_tiny_person_is_blocked_before_any_calculation():
    assert check_body(1, 50, 100)                       # the person from issue 21


def test_bmr_never_negative():
    with pytest.raises(ValueError):
        calculate_bmr(1, 50, 100, "Female")


# ---------- New 22: diet chart says when it changes the calories ----------
def test_minimum_calories_is_explained_and_reached():
    plan = make_diet_plan(600, "Keep weight", "Healthy adult")
    assert plan["kcal"] == 1200
    assert plan["warnings"]                              # it tells the user
    assert plan["totals"]["kcal"] >= 1200                # and really gives at least 1200


# ---------- New 23: very large needs ----------
def test_large_needs_are_capped_and_balanced():
    plan = make_diet_plan(5400, "Keep weight", "Healthy adult")
    assert plan["kcal"] == 4000 and plan["warnings"]
    ex = plan["exchanges"]
    assert ex["Vegetable"] > 4 and ex["Fruit"] > 3 and ex["Milk"] > 2   # not only roti grows


@pytest.mark.parametrize("tdee", [1300, 1800, 2400, 3200, 4000])
def test_chart_is_close_to_target(tdee):
    plan = make_diet_plan(tdee, "Keep weight", "Healthy adult")
    assert abs(plan["totals"]["kcal"] - plan["kcal"]) <= 100


# ---------- New 24: child values that do not fit the age ----------
from growth import check_child


def test_child_values_out_of_range():
    assert check_child(61, 10, 80)
    assert check_child(12, 0.1, 80)
    assert check_child(12.5, 10, 80)          # months must be whole
    assert check_child(12, 9.5, 75) == []


@pytest.mark.parametrize("age,weight,height", [(0, 9.5, 75), (60, 1, 110)])
def test_child_mismatch_is_flagged(age, weight, height):
    wz = child_zscore("weight", "Male", age, weight)
    hz = child_zscore("height", "Male", age, height)
    assert is_implausible("weight", wz) or is_implausible("height", hz)


def test_newborn_is_about_zero():
    assert abs(child_zscore("weight", "Male", 0, 3.3)) < 0.2
    assert abs(child_zscore("height", "Male", 0, 49.9)) < 0.2


# ---------- New 26: symbols are not wildcards ----------
@pytest.mark.parametrize("query", ["%", "_", "a%e", "ch_cken", "'; DROP TABLE foods;--"])
def test_symbols_are_not_wildcards(query):
    assert search_foods(query) == []


def test_empty_search_lists_all_foods():
    assert len(search_foods("")) > 50


# ---------- New 27: nothing is changed or ignored silently ----------
def test_recipe_too_many_grams_is_reported():
    result = analyze_recipe([("Paratha", 999_999_999)])
    assert result["skipped"] and result["total_grams"] == 0


@pytest.mark.parametrize("servings", [0, -1, 1.5])
def test_recipe_bad_servings(servings):
    with pytest.raises(ValueError):
        analyze_recipe([("Paratha", 100)], servings)


# ---------- Awish's notes: 6 meals with fixed shares ----------
from diet_chart import MEAL_SHARES, MEALS, meal_kcal
from recipe_library import RECIPES, why_not_suitable, ideas_for_meal


def test_six_meals_and_shares_add_up_to_100():
    assert MEALS == ["Breakfast", "Snack 1", "Lunch", "Snack 2", "Dinner", "Snack 3"]
    assert sum(MEAL_SHARES.values()) == 100


@pytest.mark.parametrize("kcal", [1400, 1800, 2200, 2600, 3200])
def test_each_meal_is_close_to_its_target(kcal):
    plan = make_diet_plan(kcal, "Keep weight", "Healthy adult")
    chart = plan["days"][1]
    for meal, target in plan["meal_targets"].items():
        # within 25% of the target, or within 60 kcal for the small snacks
        assert abs(meal_kcal(chart[meal]) - target) <= max(0.25 * target, 60), (meal, target)


def test_meals_keep_all_exchanges():
    plan = make_diet_plan(2000, "Keep weight", "Diabetes (Type 2)", days=7)
    for chart in plan["days"].values():
        counted = {}
        for items in chart.values():
            for it in items:
                counted[it["group"]] = counted.get(it["group"], 0) + it["count"]
        assert counted == {g: n for g, n in plan["exchanges"].items() if n}


# ---------- Recipe library ----------
def test_recipe_total_is_sum_of_ingredients():
    for r in RECIPES:
        assert abs(sum(i["kcal"] for i in r["ingredients"]) - r["total"]["kcal"]) <= 1


def test_kidney_recipes_avoid_its_foods():
    kidney_ok = [r for r in RECIPES if not why_not_suitable(r, KIDNEY)]
    assert kidney_ok, "there should be some kidney-friendly recipes"
    avoid = DISEASES[KIDNEY]["avoid"]
    for r in kidney_ok:
        for i in r["ingredients"]:
            text = f"{i['food']} {i['food_roman']}".lower()
            assert not any(w in text for w in avoid), (r["name"], text)


def test_recipe_ideas_fit_the_meal_and_condition():
    for r in ideas_for_meal("Lunch", 450, "Diabetes (Type 2)", "Lose weight"):
        assert "Main" in r["meals"]
        assert not why_not_suitable(r, "Diabetes (Type 2)", "Lose weight")
        assert abs(r["total"]["kcal"] - 450) <= 0.35 * 450


# ---------- Database always matches foods.csv ----------
def test_database_rebuilds_when_it_does_not_match_the_csv():
    import sqlite3
    from build_db import DB_FILE, database_is_current
    search_foods("")                                   # makes sure it is built
    assert database_is_current()
    conn = sqlite3.connect(DB_FILE)                    # pretend the database is old
    conn.execute("UPDATE meta SET value = 'old' WHERE key = 'csv_fingerprint'")
    conn.execute("DELETE FROM foods WHERE name_en = 'Lettuce'")
    conn.commit()
    conn.close()
    assert not database_is_current()
    assert [f["name_en"] for f in search_foods("lettuce")] == ["Lettuce"]   # rebuilt by itself
    assert database_is_current()


# ---------- Awish's exchange list (UCSF / ADA 2008) ----------
from exchange_list import ALL_GROUPS, EXCHANGE_FOODS, foods_for, not_in_list


def test_exchange_values_match_the_list():
    # carbs, protein, kcal per exchange, exactly as in the list
    expected = {"Starch": (15, 3, 80), "Lentils": (15, 7, 125), "Fruit": (15, 0, 60),
                "Milk": (15, 8, 100), "Vegetable": (5, 2, 25), "Meat": (0, 7, 45), "Fat": (0, 0, 45)}
    for g, (c, p, k) in expected.items():
        v = ALL_GROUPS[g]
        assert (v["carbs"], v["protein"], v["kcal"]) == (c, p, k), g
    assert ALL_GROUPS["Fat"]["fat"] == 5


def test_every_food_has_a_trusted_source():
    # Awish: foods missing from her list come from an authentic source (USDA), never a guess
    for r in EXCHANGE_FOODS:
        assert r["source"] == "list" or r["source"].startswith(("USDA", "Exchange list")), r


def test_missing_foods_were_added_with_source():
    names = " ".join(r["singular"] for r in not_in_list())
    for word in ["daal mash", "amrood", "kinnow", "anaar", "desi ghee", "sabudana"]:
        assert word in names
    assert all(r["usable"] for r in not_in_list())


def test_both_bmr_formulas_feed_the_diet_chart():
    from calculators import calculate_bmr
    m = calculate_bmr(60, 165, 25, "Male", "Mifflin-St Jeor")
    h = calculate_bmr(60, 165, 25, "Male", "Harris-Benedict")
    assert (m, h) == (1511, 1542)
    assert make_diet_plan(m * 1.2, "Keep weight", "Healthy adult")["kcal"] != \
           make_diet_plan(h * 1.2, "Keep weight", "Healthy adult")["kcal"]


def test_kidney_chart_has_no_lentils():
    plan = make_diet_plan(2000, "Keep weight", "Kidney disease (not on dialysis)", weight_kg=70)
    assert plan["exchanges"].get("Lentils", 0) == 0


def test_mixed_number_portion_reads_right():
    from fractions import Fraction
    assert any(r["amount"] == Fraction(5, 4) for r in EXCHANGE_FOODS)


# ---------- Awish's feedback: steps, goal change, conditions, diet history ----------
from calculators import feet_inches_to_cm, cm_to_feet_inches, bmr_steps, bmi_steps
from diet_chart import (DISEASES, goal_change, allowed_goals, make_diet_plan, prefs_from_form,
                        GOAL_STEPS)
from recipe_library import RECIPES, suitable_recipes, ideas_for_meal


def test_feet_inches():
    assert feet_inches_to_cm(5, 4) == 162.6
    assert cm_to_feet_inches(162.6) == (5, 4)


def test_steps_match_calculators():
    for formula in ("Mifflin-St Jeor", "Harris-Benedict"):
        for g in ("Male", "Female"):
            bmr = calculate_bmr(60, 165, 25, g, formula)
            assert str(bmr) in bmr_steps(60, 165, 25, g, formula)[-1]
    assert "22.0" in bmi_steps(60, 165)[-1]


@pytest.mark.parametrize("step", [250, 300, 400, 500])
def test_goal_change_steps(step):
    assert goal_change("Lose weight", step) == -step
    assert goal_change("Gain weight", step) == step
    assert goal_change("Keep weight", step) == 0


def test_goal_change_only_allowed_steps():
    with pytest.raises(ValueError):
        goal_change("Lose weight", 1000)


def test_chart_uses_chosen_change():
    p250 = make_diet_plan(2200, "Lose weight", "Healthy adult", change=250)
    p500 = make_diet_plan(2200, "Lose weight", "Healthy adult", change=500)
    assert p250["kcal"] == 1950 and p500["kcal"] == 1700


def test_every_condition_has_a_source():
    for name, d in DISEASES.items():
        if name != "Healthy adult":
            assert d.get("source"), name


def test_cancer_no_weight_loss_and_enough_protein():
    assert "Lose weight" not in allowed_goals("Cancer (general support)")
    p = make_diet_plan(2000, "Keep weight", "Cancer (general support)", weight_kg=60)
    assert p["grams"]["protein"] >= 60


def test_pregnancy_still_blocks_weight_loss():
    assert allowed_goals("Pregnancy (2nd/3rd trimester)") == ["Keep weight"]


def _chart_text(plan):
    return " ".join(str(it) for day in plan["days"].values() for items in day.values() for it in items).lower()


def test_allergy_foods_never_in_chart_or_recipes():
    prefs = prefs_from_form(likes=["Doodh (milk)", "Anda (egg)"], allergies=["Milk / dairy", "Egg"])
    p = make_diet_plan(2000, "Keep weight", "Healthy adult", days=7, prefs=prefs)
    text = _chart_text(p)
    for word in ("milk", "dahi", "egg", "lassi", "doodh"):
        assert word not in text, word
    for r in suitable_recipes(prefs=prefs):
        ing = " ".join(f"{i['food']} {i['food_roman']}" for i in r["ingredients"]).lower()
        assert "egg" not in ing and "milk" not in ing and "dahi" not in ing, r["name"]


def test_vegetarian_has_no_meat():
    prefs = prefs_from_form(diet_type="Vegetarian (no meat, no eggs)")
    text = _chart_text(make_diet_plan(2000, "Keep weight", "PCOS", days=7, prefs=prefs))
    for word in ("chicken", "fish", "mutton", "beef", "egg"):
        assert word not in text, word


def test_liked_food_comes_first():
    prefs = prefs_from_form(likes=["Kela (banana)"])
    p = make_diet_plan(2000, "Keep weight", "Healthy adult", prefs=prefs)
    assert "banana" in _chart_text(p)


def test_breakfast_time_moves_meals():
    p = make_diet_plan(2000, "Keep weight", "Healthy adult", prefs=prefs_from_form(breakfast_time="7:00 AM"))
    assert p["times"]["Breakfast"] == "7:00 AM"


def test_condition_plus_goal_together():
    p = make_diet_plan(2200, "Lose weight", "PCOS", change=300)
    assert p["kcal"] == 1900


# ---------- Ready-made recipes (Awish: "bani banai recipes") ----------
from recipe_library import recipe_options, search_recipes, why_not_suitable
from foods import search_foods


def test_about_100_recipes_with_totals():
    assert len(RECIPES) >= 100
    for r in RECIPES:
        assert r["total"]["kcal"] > 0 and len(r["ingredients"]) >= 1
        assert abs(sum(i["kcal"] for i in r["ingredients"]) - r["total"]["kcal"]) <= len(r["ingredients"])


def test_every_food_has_a_source():
    for f in search_foods(""):
        assert f["source"], f["name_en"]


def _recipe(name):
    return next(r for r in RECIPES if r["name"] == name)


@pytest.mark.parametrize("name, allergy", [
    ("Chicken box patties", "Egg"), ("Chicken box patties", "Wheat / gluten"),
    ("Chicken mayo sandwich", "Egg"), ("Doodh patti chai (less sugar)", "Milk / dairy"),
    ("Chicken macaroni", "Wheat / gluten"), ("Suji halwa (small)", "Wheat / gluten"),
    ("Suji halwa (small)", "Milk / dairy"), ("Haleem with naan", "Wheat / gluten"),
    ("Apple with peanut butter", "Peanuts"), ("Tuna sandwich", "Fish"),
    ("Seviyan with milk", "Tree nuts"), ("Cheese sandwich", "Milk / dairy"),
])
def test_hidden_allergens_are_caught(name, allergy):
    assert why_not_suitable(_recipe(name), prefs={"allergies": [allergy]})


@pytest.mark.parametrize("name", ["Nihari with naan", "Shami kabab (2 pieces)", "Aloo gosht with roti",
                                  "Tuna pasta salad", "Vegetable omelette", "Chicken box patties"])
def test_vegetarian_never_gets_meat_fish_or_egg(name):
    assert why_not_suitable(_recipe(name), prefs={"diet_type": "Vegetarian (no meat, no eggs)"})


def test_no_recipe_with_allergen_survives_any_allergy():
    from diet_chart import ALLERGY_WORDS
    from recipe_library import ingredient_text
    for allergy, words in ALLERGY_WORDS.items():
        for r in suitable_recipes(prefs={"allergies": [allergy]}):
            text = " ".join(ingredient_text(i) for i in r["ingredients"])
            assert not any(w in text for w in words), (allergy, r["name"])


def test_kidney_recipes_have_no_avoid_foods():
    for r in suitable_recipes("Kidney disease (not on dialysis)"):
        text = " ".join(f"{i['food']} {i['food_roman']}".lower() for i in r["ingredients"])
        for w in ("tamatar", "tomato", "aloo", "banana", "chickpea", "lentil", "sweet potato"):
            assert w not in text, (r["name"], w)


def test_recipe_options_closest_first_and_suitable():
    opts = recipe_options("Lunch", 450, "Diabetes (Type 2)", "Lose weight",
                          prefs={"allergies": ["Egg"]})
    gaps = [abs(r["total"]["kcal"] - 450) for r in opts]
    assert opts and gaps == sorted(gaps)
    assert all("Main" in r["meals"] for r in opts)


def test_recipe_search():
    assert any(r["name"] == "Chicken box patties" for r in search_recipes(RECIPES, "box patties"))
    assert search_recipes(RECIPES, "zzzz") == []


def test_usda_foods_name_their_fdc_id():
    for f in search_foods(""):
        if f["source"].startswith("USDA"):
            assert "FDC ID" in f["source"], f["name_en"]
    for r in EXCHANGE_FOODS:
        if r["source"].startswith("USDA"):
            assert "FDC ID" in r["source"], r


# ---------- Awish: AMDR and MNT ----------
from diet_chart import AMDR, check_split, macro_grams, default_split
from mnt import MNT, mnt_card, LINKS


def test_amdr_ranges():
    assert AMDR == {"carbs": (45, 65), "protein": (10, 35), "fat": (20, 35)}


def test_split_must_add_to_100():
    errors, _ = check_split({"carbs": 50, "protein": 20, "fat": 20})
    assert errors
    with pytest.raises(ValueError):
        macro_grams(2000, "Healthy adult", split={"carbs": 50, "protein": 20, "fat": 20})


def test_outside_amdr_is_a_note_not_an_error():
    errors, notes = check_split({"carbs": 40, "protein": 25, "fat": 35})
    assert not errors and notes


def test_chosen_split_gives_grams():
    g = macro_grams(1800, "Healthy adult", split={"carbs": 50, "protein": 20, "fat": 30})
    assert g == {"carbs": 225, "protein": 90, "fat": 60}


def test_chart_uses_chosen_split():
    p = make_diet_plan(1800, "Keep weight", "Healthy adult", split={"carbs": 50, "protein": 20, "fat": 30})
    assert p["grams"]["carbs"] == 225 and "1800 × 50% = 900 kcal ÷ 4 = 225 g" in p["macro_steps"][0]


def test_every_condition_starts_inside_its_own_split():
    for d in DISEASES:
        if not DISEASES[d].get("protein_per_kg"):
            assert sum(default_split(d).values()) == 100, d


def test_every_condition_has_an_mnt_card_with_a_source():
    for d in DISEASES:
        card = mnt_card(d)
        assert card["targets"] and card["links"], d
        for title, url in card["links"]:
            assert url.startswith("https://")


def test_mnt_avoid_matches_chart_and_recipes():
    from recipe_library import RECIPE_AVOID
    for d in DISEASES:
        avoid = mnt_card(d)["avoid"]
        assert set(DISEASES[d]["avoid"]) <= set(avoid) and set(RECIPE_AVOID.get(d, [])) <= set(avoid), d
