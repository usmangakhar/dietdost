# exchange_list.py
# Reads the exchange list from two CSV files. Logic only, no Streamlit.
#   data/exchange_groups.csv : what ONE exchange of each group gives (carbs, protein, fat, kcal)
#   data/exchange_foods.csv  : which foods make ONE exchange (e.g. 1 small chapatti = 1 Starch)
# Source: Awish's list = UCSF "Food Exchange Lists", compiled from "Choose Your Foods:
# Exchange Lists for Diabetes" (American Dietetic Association and American Diabetes Association, 2008).
# Pakistani foods that are NOT in that list were added from another trusted source
# (USDA FoodData Central), and the "source" column says which one. Awish said to do this.
# A food marked "to be checked" has no trusted source yet and is never used in the chart.
import csv
import os
from fractions import Fraction

DATA = os.path.join(os.path.dirname(__file__), "data")
SOURCE = ("UCSF Food Exchange Lists, compiled from Choose Your Foods: Exchange Lists for Diabetes "
          "(ADA, 2008)")


def _number(text):
    value = float(text)
    return int(value) if value == int(value) else value


def load_groups(path=os.path.join(DATA, "exchange_groups.csv")):
    """{"Milk": {"label": ..., "carbs": 15, "protein": 8, "fat": 1, "kcal": 100, ...}, ...}"""
    groups = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            groups[row["group"]] = {"label": row["label"], "carbs": _number(row["carbs_g"]),
                                    "protein": _number(row["protein_g"]), "fat": _number(row["fat_g"]),
                                    "kcal": _number(row["kcal"]), "used": row["used_in_chart"] == "yes",
                                    "note": row["note"], "source": row["source"]}
    return groups


def load_foods(path=os.path.join(DATA, "exchange_foods.csv")):
    """[{"group": "Starch", "amount": Fraction(1, 3), "singular": ..., "plural": ...,
         "when": ["main"], "in_list": True}, ...]"""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        whole, _, part = row["amount"].partition(" ")              # "1 1/4" -> 1 + 1/4
        row["amount"] = Fraction(whole) + (Fraction(part) if part else 0)
        row["when"] = row["when"].split(";")
        row["in_list"] = row["source"] == "list"                    # from Awish's list itself
        row["usable"] = row["source"] != "to be checked"            # list or another trusted source
    return rows


ALL_GROUPS = load_groups()
EXCHANGES = {g: v for g, v in ALL_GROUPS.items() if v["used"]}     # the groups the diet chart uses
EXCHANGE_FOODS = load_foods()

# Which tag each of the 6 meals uses in the "when" column
MEAL_TAG = {"Breakfast": "breakfast", "Snack 1": "snack", "Lunch": "main",
            "Snack 2": "snack", "Dinner": "main", "Snack 3": "snack"}


def foods_for(group, meal=None, only_list=True):
    """Foods for one group as (amount, singular, plural), only those that suit this meal
    (e.g. crackers only in snacks, rice only at lunch or dinner).
    only_list=True: only foods with a trusted source (the diet chart uses these)."""
    tag = MEAL_TAG.get(meal)
    return [(r["amount"], r["singular"], r["plural"]) for r in EXCHANGE_FOODS
            if r["group"] == group and (r["usable"] or not only_list)
            and (tag is None or "any" in r["when"] or tag in r["when"])]


def not_in_list():
    """Foods that are NOT in Awish's list (added from another source, or still to be checked)."""
    return [r for r in EXCHANGE_FOODS if not r["in_list"]]


def source_label(row):
    """Short tag for the Exchange List page."""
    if row["in_list"]:
        return "From list"
    if row["usable"]:
        return "Other source: " + row["source"]
    return "⚠️ To be checked"
