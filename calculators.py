# calculators.py
# Logic only. No Streamlit here, so we can reuse it in FastAPI and Flutter later.
# Formulas must be checked by my wife before real use.


def calculate_bmi(weight_kg, height_cm):
    """BMI = weight (kg) / height (m) squared."""
    height_m = height_cm / 100          # change cm to meters
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 1)                # keep 1 decimal place


# TODO: verify with teacher (WHO cut-offs; Asian cut-offs are lower: normal 18.5-22.9)
def bmi_category(bmi):
    """WHO adult categories. (Ask wife: should we use Asian cut-offs?)"""
    if bmi < 18.5:
        return "Underweight"
    elif bmi < 25:
        return "Normal"
    elif bmi < 30:
        return "Overweight"
    else:
        return "Obese"


# ---- Day 4: BMR and TDEE ----

def calculate_bmr(weight_kg, height_cm, age, gender, formula="Mifflin-St Jeor"):
    """Calories the body burns at full rest. Pick one of two formulas.
    Mifflin-St Jeor is the default: checked by wife, this is what UAF teaches."""
    if formula == "Mifflin-St Jeor":
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age
        if gender == "Male":
            bmr = bmr + 5
        else:
            bmr = bmr - 161
    else:
        # Harris-Benedict (revised 1984 version)
        # TODO: verify with teacher (some books use the 1919 numbers)
        if gender == "Male":
            bmr = 88.362 + 13.397 * weight_kg + 4.799 * height_cm - 5.677 * age
        else:
            bmr = 447.593 + 9.247 * weight_kg + 3.098 * height_cm - 4.330 * age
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

def calculate_ibw(height_cm, gender, formula="Devine"):
    """Ideal Body Weight. Devine is the default: checked by wife, UAF teaches it.
    Devine: men 50 kg, women 45.5 kg at 5 feet, + 2.3 kg per extra inch.
    Hamwi:  men 48 kg + 2.7 kg/inch, women 45.5 kg + 2.3 kg/inch."""
    inches_over_5ft = (height_cm / 2.54) - 60   # 5 feet = 60 inches
    if inches_over_5ft < 0:
        inches_over_5ft = 0                     # formulas are for people 5 ft or taller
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


def calculate_protein(weight_kg, group):
    """Protein (g/day) = body weight x grams per kg for the group."""
    return round(weight_kg * PROTEIN_NEEDS[group])
