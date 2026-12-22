# foods.py
# Pakistani food database. Logic only, no Streamlit.
# Data lives in SQLite (data/smartdietpk.db), built from data/foods.csv by build_db.py.
# All values are per 100 g.
# TODO: verify with teacher (all nutrient values are estimates from general food tables)
import difflib
import sqlite3
from build_db import build_database, database_is_current, DB_FILE

NUTRIENTS = ["kcal", "protein_g", "carbs_g", "fat_g", "fiber_g"]


def run_query(sql, params=()):
    """Run a SELECT and return a list of dictionaries.
    First checks that the database matches foods.csv (by content, not file dates),
    and rebuilds it if not. So a changed CSV is used at once, even while the app runs."""
    if not database_is_current():
        build_database()
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row      # lets us use row["name_en"]
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_categories():
    """All food groups, e.g. Grains, Pulses, Fruits."""
    rows = run_query("SELECT DISTINCT category FROM foods ORDER BY category")
    return [r["category"] for r in rows]


def normalize(text):
    """Make spellings match: 'Daal', 'dal' -> 'dal'; 'aaloo', 'aloo' -> 'alu'; 'anday' -> 'anda'."""
    # Only letters count. Symbols like % _ ' ; become spaces (no wildcards, no tricks)
    text = "".join(ch if ch.isalpha() else " " for ch in text.lower())
    text = text.replace("oo", "u").replace("ee", "i")
    # remove double letters: "daal" -> "dal", "anday" stays
    out = ""
    for ch in text:
        if not out or ch != out[-1]:
            out += ch
    # common Roman Urdu endings: "anday" -> "anda", "aaloo" handled above
    words = [w[:-2] + "a" if w.endswith(("ay", "ey", "ae")) else w for w in out.split()]
    return " ".join(w for w in words if w)


def matches(q, food):
    """Short words must match the START of a word ('egg' should not match 'pomEGranate')."""
    for name in (normalize(food["name_en"]), normalize(food["name_roman"])):
        if len(q) >= 4 and q in name:
            return True
        if any(word.startswith(q) for word in name.split()) or name.startswith(q):
            return True
    return False


def search_foods(query, category="All"):
    """Find foods by English OR Roman Urdu name. Empty search = all foods.
    Different spellings work (dal/daal, aloo/aaloo, anda/anday), and small typos too."""
    sql, params = "SELECT * FROM foods", []
    if category != "All":
        sql += " WHERE category = ?"
        params.append(category)
    foods = run_query(sql + " ORDER BY name_en", params)

    q = normalize(query)
    if not query.strip():
        return foods                     # empty search box = all foods
    if not q:
        return []                        # only symbols, e.g. "%" or "_" = nothing
    found = [f for f in foods if matches(q, f)]
    if found or any(not (ch.isalpha() or ch.isspace()) for ch in query):
        return found                     # symbols in the search: no guessing

    # No exact match: try close spellings (for example "chiken" -> "chicken")
    words = {}
    for f in foods:
        for w in normalize(f["name_en"] + " " + f["name_roman"]).split():
            words.setdefault(w, []).append(f)
    close = difflib.get_close_matches(q, words.keys(), n=3, cutoff=0.75)
    result = []
    for w in close:
        for f in words[w]:
            if f not in result:
                result.append(f)
    return result


def food_label(food):
    """Name shown in lists: 'Chapati (whole wheat roti) (Roti)', or just 'Paratha' if both names match."""
    if normalize(food["name_en"]) == normalize(food["name_roman"]):
        return food["name_en"]
    return f"{food['name_en']} ({food['name_roman']})"


def nutrients_for(food, grams):
    """Values are per 100 g, so scale them to the grams eaten."""
    factor = grams / 100
    values = {n: round(food[n] * factor, 1) for n in NUTRIENTS}
    values["kcal"] = round(values["kcal"])          # energy without decimals
    return values


def piece_text(food):
    """'almond (1.2 g)' for foods that come in pieces, else None."""
    if not food.get("piece_g"):
        return None
    return f"{food['piece_name']} ({food['piece_g']:g} g)"


def grams_for(food, amount, by_piece=False):
    """Turn what the student typed into grams. 10 almonds -> 10 x 1.2 g = 12 g."""
    if by_piece:
        if not food.get("piece_g"):
            raise ValueError(f"{food['name_en']} has no piece size. Use grams.")
        return round(amount * food["piece_g"], 1)
    return amount
