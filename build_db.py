# build_db.py
# Turns data/foods.csv into a SQLite database: data/smartdietpk.db
# Run it again any time you change foods.csv:  python build_db.py
import csv
import hashlib
import os
import sqlite3

FOLDER = os.path.join(os.path.dirname(__file__), "data")
CSV_FILE = os.path.join(FOLDER, "foods.csv")
DB_FILE = os.path.join(FOLDER, "smartdietpk.db")


def csv_fingerprint():
    """A short code made from the CSV's content. It changes whenever any value changes."""
    with open(CSV_FILE, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def database_is_current():
    """True if the database was built from the CSV exactly as it is now."""
    if not os.path.exists(DB_FILE):
        return False
    try:
        conn = sqlite3.connect(DB_FILE)
        row = conn.execute("SELECT value FROM meta WHERE key = 'csv_fingerprint'").fetchone()
        conn.close()
    except sqlite3.Error:            # old database without the meta table, or a broken file
        return False
    return row is not None and row[0] == csv_fingerprint()


def build_database():
    conn = sqlite3.connect(DB_FILE)          # opens the file (creates it if missing)
    cur = conn.cursor()

    # Start fresh: delete the old table and make a new one
    cur.execute("DROP TABLE IF EXISTS foods")
    cur.execute("""
        CREATE TABLE foods (
            id         INTEGER PRIMARY KEY,
            name_en    TEXT NOT NULL,
            name_roman TEXT NOT NULL,
            category   TEXT,
            kcal       REAL,
            protein_g  REAL,
            carbs_g    REAL,
            fat_g      REAL,
            fiber_g    REAL,
            piece_name TEXT,          -- e.g. "almond" (empty if the food has no pieces)
            piece_g    REAL,          -- grams in ONE piece. TODO: verify with teacher
            contains   TEXT,          -- hidden ingredients, e.g. "egg" in mayonnaise (for allergies)
            source     TEXT           -- where the numbers come from
        )
    """)

    # Copy every row from the CSV into the table
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cur.execute(
                "INSERT INTO foods (name_en, name_roman, category, kcal, protein_g, carbs_g, fat_g, fiber_g, "
                "piece_name, piece_g, contains, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (row["name_en"], row["name_roman"], row["category"], row["kcal"],
                 row["protein_g"], row["carbs_g"], row["fat_g"], row["fiber_g"],
                 row.get("piece_name") or None, row.get("piece_g") or None,
                 row.get("contains", ""), row.get("source", "")),
            )

    # Remember which CSV this database was built from (see database_is_current)
    cur.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
    cur.execute("INSERT OR REPLACE INTO meta VALUES ('csv_fingerprint', ?)", (csv_fingerprint(),))

    conn.commit()       # save changes
    count = cur.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    conn.close()
    return count


if __name__ == "__main__":
    print(f"Database built with {build_database()} foods.")
