# growth.py
# Child growth checker (0-5 years) using WHO Child Growth Standards.
# Logic only, no Streamlit. Data: data/who_growth.csv (official WHO L, M, S values).
import csv
import os

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "who_growth.csv")


def load_who_table():
    """Read the CSV once into a dictionary: (indicator, sex, month) -> (L, M, S)."""
    table = {}
    with open(DATA_FILE) as f:
        for row in csv.DictReader(f):
            key = (row["indicator"], row["sex"], int(row["month"]))
            table[key] = (float(row["L"]), float(row["M"]), float(row["S"]))
    return table


WHO_TABLE = load_who_table()


def calculate_zscore(value, L, M, S):
    """WHO LMS formula. Z-score = how many 'steps' a child is from the average child."""
    return round(((value / M) ** L - 1) / (L * S), 2)


def child_zscore(indicator, sex, age_months, value):
    """indicator is "weight" (kg) or "height" (cm). Age must be 0 to 60 months."""
    L, M, S = WHO_TABLE[(indicator, sex, age_months)]
    return calculate_zscore(value, L, M, S)


# TODO: verify with teacher (WHO classification words)
def weight_status(z):
    if z < -3:
        return "Severely underweight"
    elif z < -2:
        return "Underweight"
    elif z <= 2:
        return "Normal"
    else:
        return "Above normal (check weight-for-height)"


# TODO: verify with teacher (WHO classification words)
def height_status(z):
    if z < -3:
        return "Severely stunted"
    elif z < -2:
        return "Stunted"
    elif z <= 3:
        return "Normal"
    else:
        return "Very tall"
