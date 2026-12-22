# exchange_list.py
# Reads the exchange list from two CSV files. Logic only, no Streamlit.
#   data/exchange_groups.csv : what ONE exchange of each group gives (carbs, protein, fat, kcal)
#   data/exchange_foods.csv  : which foods make ONE exchange (e.g. 1 small roti = 1 Starch)
# To use Awish's (UAF) list, only these two files need to change. No code changes.
import csv
import os
from fractions import Fraction

DATA = os.path.join(os.path.dirname(__file__), "data")


def load_groups(path=os.path.join(DATA, "exchange_groups.csv")):
    """{"Milk": {"carbs": 12, "protein": 8, "fat": 5, "kcal": 120, "note": ..., "source": ...}, ...}"""
    groups = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            groups[row["group"]] = {"carbs": float(row["carbs_g"]), "protein": float(row["protein_g"]),
                                    "fat": float(row["fat_g"]), "kcal": float(row["kcal"]),
                                    "note": row["note"], "source": row["source"]}
    return groups


def load_foods(path=os.path.join(DATA, "exchange_foods.csv")):
    """[{"group": "Starch", "amount": Fraction(1, 3), "singular": ..., "plural": ..., "when": "any"}, ...]"""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["amount"] = Fraction(row["amount"])          # "1/3" -> 1/3, "30" -> 30
    return rows


EXCHANGES = load_groups()
EXCHANGE_FOODS = load_foods()


def foods_for(group, meal=None):
    """Foods for one group as (amount, singular, plural). Some foods are only for breakfast
    (daliya) or never for breakfast (rice, daal)."""
    result = []
    for row in EXCHANGE_FOODS:
        if row["group"] != group:
            continue
        if row["when"] == "breakfast" and meal != "Breakfast":
            continue
        if row["when"] == "not_breakfast" and meal == "Breakfast":
            continue
        result.append((row["amount"], row["singular"], row["plural"]))
    return result
