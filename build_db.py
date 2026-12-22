# build_db.py
# Turns data/foods.csv into a SQLite database: data/smartdietpk.db
# Run it again any time you change foods.csv:  python build_db.py
import csv
import os
import sqlite3

FOLDER = os.path.join(os.path.dirname(__file__), "data")
CSV_FILE = os.path.join(FOLDER, "foods.csv")
DB_FILE = os.path.join(FOLDER, "smartdietpk.db")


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
            fiber_g    REAL
        )
    """)

    # Copy every row from the CSV into the table
    with open(CSV_FILE) as f:
        for row in csv.DictReader(f):
            cur.execute(
                "INSERT INTO foods (name_en, name_roman, category, kcal, protein_g, carbs_g, fat_g, fiber_g) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (row["name_en"], row["name_roman"], row["category"], row["kcal"],
                 row["protein_g"], row["carbs_g"], row["fat_g"], row["fiber_g"]),
            )

    conn.commit()       # save changes
    count = cur.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    conn.close()
    return count


if __name__ == "__main__":
    print(f"Database built with {build_database()} foods.")
