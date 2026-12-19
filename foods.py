# foods.py
# Pakistani food database. Logic only, no Streamlit.
# Data lives in SQLite (data/dietdost.db), built from data/foods.csv by build_db.py.
# All values are per 100 g.
# TODO: verify with teacher (all nutrient values are estimates from general food tables)
import os
import sqlite3
from build_db import build_database, DB_FILE

NUTRIENTS = ["kcal", "protein_g", "carbs_g", "fat_g", "fiber_g"]

# If the database file is missing (for example on a new computer), build it
if not os.path.exists(DB_FILE):
    build_database()


def run_query(sql, params=()):
    """Run a SELECT and return a list of dictionaries."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row      # lets us use row["name_en"]
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_categories():
    """All food groups, e.g. Grains, Pulses, Fruits."""
    rows = run_query("SELECT DISTINCT category FROM foods ORDER BY category")
    return [r["category"] for r in rows]


def search_foods(query, category="All"):
    """Find foods by English OR Roman Urdu name. Empty search = all foods."""
    text = f"%{query.strip()}%"         # % means "anything before or after"
    sql = "SELECT * FROM foods WHERE (name_en LIKE ? OR name_roman LIKE ?)"
    params = [text, text]
    if category != "All":
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY name_en"
    return run_query(sql, params)


def nutrients_for(food, grams):
    """Values are per 100 g, so scale them to the grams eaten."""
    factor = grams / 100
    return {n: round(food[n] * factor, 1) for n in NUTRIENTS}
