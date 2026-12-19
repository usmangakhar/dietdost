# growth.py
# Child growth checker (0-5 years) using WHO Child Growth Standards.
# Logic only, no Streamlit. Data (official WHO L, M, S values):
#   data/who_growth.csv             -> weight-for-age, height-for-age (by month)
#   data/who_weight_for_height.csv  -> weight-for-length (<2 y) and weight-for-height (2-5 y)
import csv
import os

FOLDER = os.path.join(os.path.dirname(__file__), "data")


def load_age_table():
    """(indicator, sex, month) -> (L, M, S)"""
    table = {}
    with open(os.path.join(FOLDER, "who_growth.csv")) as f:
        for row in csv.DictReader(f):
            key = (row["indicator"], row["sex"], int(row["month"]))
            table[key] = (float(row["L"]), float(row["M"]), float(row["S"]))
    return table


def load_size_table():
    """(indicator, sex) -> list of (size_cm, L, M, S), sorted by size"""
    table = {}
    with open(os.path.join(FOLDER, "who_weight_for_height.csv")) as f:
        for row in csv.DictReader(f):
            key = (row["indicator"], row["sex"])
            table.setdefault(key, []).append(
                (float(row["size_cm"]), float(row["L"]), float(row["M"]), float(row["S"])))
    return {k: sorted(v) for k, v in table.items()}


WHO_TABLE = load_age_table()
WFH_TABLE = load_size_table()

# WHO says z-scores outside these limits are almost surely a measuring/typing error
IMPLAUSIBLE = {"weight": (-6, 5), "height": (-6, 6), "wfh": (-5, 5)}


def calculate_zscore(value, L, M, S, adjust=False):
    """WHO LMS formula. Z-score = how many 'steps' a child is from the average child.
    adjust=True uses WHO's special rule beyond +3 / -3 (for weight-based indicators)."""
    z = ((value / M) ** L - 1) / (L * S)
    if adjust and z > 3:
        sd3 = M * (1 + L * S * 3) ** (1 / L)
        sd2 = M * (1 + L * S * 2) ** (1 / L)
        z = 3 + (value - sd3) / (sd3 - sd2)
    elif adjust and z < -3:
        sd3 = M * (1 + L * S * -3) ** (1 / L)
        sd2 = M * (1 + L * S * -2) ** (1 / L)
        z = -3 + (value - sd3) / (sd2 - sd3)
    return round(z, 2) + 0.0   # "+ 0.0" turns -0.0 into 0.0


CHILD_LIMITS = {"age": (0, 60), "weight": (0.5, 40), "height": (38, 130)}


def check_child(age_months, weight_kg, height_cm):
    """Returns a list of problems. Empty list = values can be checked."""
    problems = []
    for name, value, unit in [("age", age_months, "months"), ("weight", weight_kg, "kg"),
                              ("height", height_cm, "cm")]:
        low, high = CHILD_LIMITS[name]
        if value is None or not low <= value <= high:
            problems.append(f"{name.capitalize()} must be {low} to {high} {unit} (you entered {value}).")
    if age_months is not None and age_months != int(age_months):
        problems.append("Age must be whole months.")
    return problems


def child_zscore(indicator, sex, age_months, value):
    """indicator is "weight" (kg) or "height" (cm). Age must be 0 to 60 months."""
    if not 0 <= age_months <= 60:
        raise ValueError("Age must be 0 to 60 months.")
    L, M, S = WHO_TABLE[(indicator, sex, age_months)]
    return calculate_zscore(value, L, M, S, adjust=(indicator == "weight"))


def weight_for_height_zscore(sex, age_months, height_cm, weight_kg):
    """Under 2 years: weight-for-LENGTH (lying down). 2-5 years: weight-for-HEIGHT (standing).
    Returns None if the height is outside the WHO table."""
    rows = WFH_TABLE[("length" if age_months < 24 else "height", sex)]
    if not rows[0][0] <= height_cm <= rows[-1][0]:
        return None
    # Find the two table rows around this height and blend them (linear interpolation)
    for (h1, L1, M1, S1), (h2, L2, M2, S2) in zip(rows, rows[1:]):
        if h1 <= height_cm <= h2:
            t = (height_cm - h1) / (h2 - h1)
            L, M, S = L1 + t * (L2 - L1), M1 + t * (M2 - M1), S1 + t * (S2 - S1)
            return calculate_zscore(weight_kg, L, M, S, adjust=True)
    return None


def is_implausible(indicator, z):
    """True if WHO would treat this z-score as a data error."""
    low, high = IMPLAUSIBLE[indicator]
    return z is not None and not (low <= z <= high)


# TODO: verify with teacher (WHO classification words)
def weight_status(z):
    if z < -3:
        return "Severely underweight"
    elif z < -2:
        return "Underweight"
    elif z <= 2:
        return "Normal"
    else:
        return "Above normal (see weight-for-height)"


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


# TODO: verify with teacher (WHO classification words)
def wfh_status(z):
    if z < -3:
        return "Severely wasted"
    elif z < -2:
        return "Wasted"
    elif z <= 1:
        return "Normal"
    elif z <= 2:
        return "Possible risk of overweight"
    elif z <= 3:
        return "Overweight"
    else:
        return "Obese"
