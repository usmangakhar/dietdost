# calculators.py
# Logic only. No Streamlit here, so we can reuse it in FastAPI and Flutter later.
# All these formulas are for ADULTS (18+). Children use growth.py instead.

ADULT_MIN_AGE = 18

# Limits for "is this even possible?" checks (outside = probably a typing mistake)
LIMITS = {"weight": (25, 250), "height": (120, 220), "age": (18, 100), "bmi": (12, 70)}


def check_body(weight_kg, height_cm, age=None):
    """Returns a list of problems. Empty list = values look OK."""
    problems = []
    low, high = LIMITS["weight"]
    if not low <= weight_kg <= high:
        problems.append(f"Weight {weight_kg} kg looks wrong (expected {low} to {high} kg).")
    low, high = LIMITS["height"]
    if not low <= height_cm <= high:
        problems.append(f"Height {height_cm} cm looks wrong (expected {low} to {high} cm).")
    if age is not None:
        low, high = LIMITS["age"]
        if not low <= age <= high:
            problems.append(f"Age {age} is outside {low} to {high}. These tools are for adults; "
                            "use Child Growth for children.")
    if not problems:
        bmi = calculate_bmi(weight_kg, height_cm)
        low, high = LIMITS["bmi"]
        if not low <= bmi <= high:
            problems.append(f"Weight and height give a BMI of {bmi}, which is not realistic. "
                            "Please check both values.")
    return problems


def calculate_bmi(weight_kg, height_cm):
    """BMI = weight (kg) / height (m) squared."""
    height_m = height_cm / 100          # change cm to meters
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 1)                # keep 1 decimal place


# Upper limit of each category. South Asian is the default because the app is for Pakistan.
# TODO: verify with teacher (WHO 2004 Asian cut-offs, used in Pakistan)
BMI_STANDARDS = {
    "South Asian (WHO Asia)": [(18.5, "Underweight"), (23, "Normal"), (25, "Overweight"),
                               (float("inf"), "Obese")],
    "International (WHO)":    [(18.5, "Underweight"), (25, "Normal"), (30, "Overweight"),
                               (float("inf"), "Obese")],
}
DEFAULT_BMI_STANDARD = "South Asian (WHO Asia)"


def bmi_category(bmi, standard=DEFAULT_BMI_STANDARD):
    """Underweight / Normal / Overweight / Obese, using the chosen cut-offs."""
    for upper, name in BMI_STANDARDS[standard]:
        if bmi < upper:
            return name


def healthy_weight_range(height_cm, standard=DEFAULT_BMI_STANDARD):
    """The weights (kg) that give a 'Normal' BMI for this height."""
    height_m = height_cm / 100
    low_bmi = BMI_STANDARDS[standard][0][0]       # 18.5
    high_bmi = BMI_STANDARDS[standard][1][0]      # 23 (Asian) or 25 (WHO)
    return round(low_bmi * height_m ** 2, 1), round((high_bmi - 0.1) * height_m ** 2, 1)


# ---- Day 4: BMR and TDEE ----

def calculate_bmr(weight_kg, height_cm, age, gender, formula="Mifflin-St Jeor"):
    """Calories the body burns at full rest. Pick one of two formulas.
    Mifflin-St Jeor is the default: checked by wife, this is what UAF teaches."""
    if age < ADULT_MIN_AGE:
        raise ValueError("BMR formulas here are for adults (18+).")
    if formula == "Mifflin-St Jeor":
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age
        if gender == "Male":
            bmr = bmr + 5
        else:
            bmr = bmr - 161
    else:
        # Harris-Benedict (revised 1984 version)
        # Awish: keep both formulas. Mifflin-St Jeor stays the default.
        if gender == "Male":
            bmr = 88.362 + 13.397 * weight_kg + 4.799 * height_cm - 5.677 * age
        else:
            bmr = 447.593 + 9.247 * weight_kg + 3.098 * height_cm - 4.330 * age
    if bmr <= 0:
        raise ValueError("These values give an impossible BMR. Please check weight, height and age.")
    return round(bmr)


# How active the person is -> multiply BMR by this number
# TODO: verify with teacher (standard textbook factors)
ACTIVITY_LEVELS = {
    "Sedentary (little or no exercise)": 1.2,
    "Light (1-3 days a week)": 1.375,
    "Moderate (3-5 days a week)": 1.55,
    "Active (6-7 days a week)": 1.725,
    "Very active (hard work or 2x training)": 1.9,
}


def calculate_tdee(bmr, activity_level):
    """TDEE = BMR x activity factor. Total calories burned in a day."""
    factor = ACTIVITY_LEVELS[activity_level]
    return round(bmr * factor)


# ---- Day 5: Ideal Body Weight and Protein ----

FIVE_FEET_CM = 152.4


def calculate_ibw(height_cm, gender, formula="Devine"):
    """Ideal Body Weight. Devine is the default: checked by wife, UAF teaches it.
    Devine: men 50 kg, women 45.5 kg at 5 feet, + 2.3 kg per extra inch.
    Hamwi:  men 48 kg + 2.7 kg/inch, women 45.5 kg + 2.3 kg/inch.
    Returns None under 5 feet, because these formulas are not valid there."""
    if height_cm < FIVE_FEET_CM:
        return None
    inches_over_5ft = (height_cm / 2.54) - 60   # 5 feet = 60 inches
    if formula == "Devine":
        if gender == "Male":
            ibw = 50 + 2.3 * inches_over_5ft
        else:
            ibw = 45.5 + 2.3 * inches_over_5ft
    else:
        # Hamwi (extra choice)
        if gender == "Male":
            ibw = 48 + 2.7 * inches_over_5ft
        else:
            ibw = 45.5 + 2.3 * inches_over_5ft
    return round(ibw, 1)


# Grams of protein per kg of body weight, per day
# TODO: verify with teacher (common textbook values)
PROTEIN_NEEDS = {
    "Healthy adult": 0.8,
    "Elderly (65+)": 1.0,
    "Pregnancy": 1.1,
    "Active / gym": 1.4,
}


def protein_groups_for(gender, age):
    """Only the groups that make sense for this person."""
    groups = ["Healthy adult", "Active / gym"]
    if age >= 65:
        groups.insert(1, "Elderly (65+)")
    if gender == "Female" and age <= 50:
        groups.append("Pregnancy")
    return groups


def calculate_protein(weight_kg, group, gender=None, age=None):
    """Protein (g/day) = body weight x grams per kg for the group.
    If gender and age are given, the group is checked first."""
    if gender is not None and age is not None and group not in protein_groups_for(gender, age):
        raise ValueError(f"'{group}' does not fit a {age}-year-old {gender.lower()}.")
    return round(weight_kg * PROTEIN_NEEDS[group])


# ---- Show the working: every calculation step by step (Awish asked for this) ----

def feet_inches_to_cm(feet, inches):
    """5 ft 4 in -> 162.6 cm  (1 inch = 2.54 cm)."""
    return round((feet * 12 + inches) * 2.54, 1)


def cm_to_feet_inches(height_cm):
    """162.6 cm -> (5, 4)."""
    total_inches = round(height_cm / 2.54)
    return total_inches // 12, total_inches % 12


def bmi_steps(weight_kg, height_cm):
    """The BMI working as a list of lines."""
    m = height_cm / 100
    return [f"Height in metres = {height_cm:g} ÷ 100 = {m:.3f} m",
            f"Height² = {m:.3f} × {m:.3f} = {m * m:.3f} m²",
            f"BMI = weight ÷ height² = {weight_kg:g} ÷ {m * m:.3f} = {calculate_bmi(weight_kg, height_cm)} kg/m²"]


BMR_FORMULAS = {
    ("Mifflin-St Jeor", "Male"): "BMR = 10 × weight + 6.25 × height − 5 × age + 5",
    ("Mifflin-St Jeor", "Female"): "BMR = 10 × weight + 6.25 × height − 5 × age − 161",
    ("Harris-Benedict", "Male"): "BMR = 88.362 + 13.397 × weight + 4.799 × height − 5.677 × age",
    ("Harris-Benedict", "Female"): "BMR = 447.593 + 9.247 × weight + 3.098 × height − 4.330 × age",
}


def bmr_steps(weight_kg, height_cm, age, gender, formula="Mifflin-St Jeor"):
    """The BMR working with the person's own numbers put in."""
    w, h, a = weight_kg, height_cm, age
    if formula == "Mifflin-St Jeor":
        end = "+ 5" if gender == "Male" else "− 161"
        parts = f"{10 * w:g} + {6.25 * h:g} − {5 * a:g} {end}"
        numbers = f"10 × {w:g} + 6.25 × {h:g} − 5 × {a} {end}"
    elif gender == "Male":
        numbers = f"88.362 + 13.397 × {w:g} + 4.799 × {h:g} − 5.677 × {a}"
        parts = f"88.362 + {13.397 * w:.1f} + {4.799 * h:.1f} − {5.677 * a:.1f}"
    else:
        numbers = f"447.593 + 9.247 × {w:g} + 3.098 × {h:g} − 4.330 × {a}"
        parts = f"447.593 + {9.247 * w:.1f} + {3.098 * h:.1f} − {4.330 * a:.1f}"
    return [f"Formula ({formula}, {gender.lower()}): {BMR_FORMULAS[(formula, gender)]}",
            f"Put in your numbers: {numbers}",
            f"= {parts}",
            f"= {calculate_bmr(w, h, a, gender, formula)} kcal/day (calories at full rest)"]


def tdee_steps(bmr, activity_level):
    factor = ACTIVITY_LEVELS[activity_level]
    return [f"TDEE = BMR × activity factor = {bmr} × {factor} = {calculate_tdee(bmr, activity_level)} kcal/day"]
