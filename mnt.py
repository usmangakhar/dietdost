# mnt.py
# Medical Nutrition Therapy (MNT) card for each condition: give more, give less, add, main targets.
# Logic only, no Streamlit, so FastAPI and the Flutter app can use it later.
#
# Each line either comes from the linked guideline, or ends with " *" = our own reading of it.
# The "Avoid" list is NOT written here: it is built from the same lists the diet chart and the
# recipe library use, so the card, the chart and the recipes always agree.
# TODO: verify with teacher (every card, especially the lines marked *)
from diet_chart import DISEASES
from recipe_library import RECIPE_AVOID, GOAL_AVOID

OUR_READING = "*"   # marks a line that is our own reading, not a target taken from the guideline

LINKS = {
    "WHO": ("WHO Healthy diet fact sheet", "https://www.who.int/news-room/fact-sheets/detail/healthy-diet"),
    "AMDR": ("National Academies: AMDR (IOM DRI 2002/2005)", "https://www.nationalacademies.org/read/27957/chapter/5"),
    "ADA": ("ADA Standards of Care in Diabetes 2025, section 5", "https://pubmed.ncbi.nlm.nih.gov/39651983/"),
    "DASH": ("NHLBI: Following the DASH eating plan", "https://www.nhlbi.nih.gov/health/dash/following-dash"),
    "PREG": ("UW: Nutrition and normal pregnancy (energy)", "https://depts.washington.edu/pwdlearn/revfirststeps/module2/3b.php"),
    "IRON": ("NIH ODS: Iron fact sheet", "https://ods.od.nih.gov/factsheets/Iron-HealthProfessional/"),
    "KDOQI": ("KDOQI 2020 nutrition in CKD (commentary, J Ren Nutr)", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8045140"),
    "AHA": ("AHA 2021 Dietary Guidance (ACC summary)",
            "https://www.acc.org/latest-in-cardiology/ten-points-to-remember/2021/11/23/19/45/2021-dietary-guidance-to-improve"),
    "PCOS": ("International PCOS Guideline 2023", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10505534/"),
    "THYROID": ("VA: Levothyroxine and diet", "https://www.nutrition.va.gov/docs/UpdatedPatientEd/LevothyroxineandDietAug2023.pdf"),
    "EASL": ("EASL-EASD-EASO MASLD guideline 2024", "https://karger.com/doi/10.1159/000539371"),
    "ACR": ("ACR 2020 gout guideline (AAFP summary)", "https://www.aafp.org/pubs/afp/issues/2021/0800/p209.html"),
    "ACG": ("ACG 2022 GERD guideline", "https://pmc.ncbi.nlm.nih.gov/articles/8754510"),
    "ESPEN": ("ESPEN energy and protein targets in cancer (Nutrients 2023)", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10574131"),
}

MNT = {
    "Healthy adult": {
        "targets": ["Salt under 5 g a day (2 g sodium)", "At least 400 g fruit and vegetables a day",
                    "Free sugars under 10% of calories", "Fat 30% of calories or less; saturated fat under 10%"],
        "more": ["Fruit and vegetables", "Whole grains, daal and nuts"],
        "less": ["Salt", "Sugar and sweet drinks", "Ghee, butter and fried food"],
        "add": ["A variety of foods every day *"],
        "links": ["WHO"]},
    "Diabetes (Type 2)": {
        "targets": ["No single best carbs/protein/fat %: set it for the patient *",
                    "Fibre about 14 g per 1,000 kcal *", "Sodium under 2,300 mg a day *"],
        "more": ["Non-starchy vegetables *", "Whole grains, daal, chanay *"],
        "less": ["Refined flour and white rice *", "Fruit juice *"],
        "add": ["Meals at fixed times, carbs spread over the day *"],
        "links": ["ADA"]},
    "Hypertension": {
        "targets": ["Sodium 2,300 mg a day at most; 1,500 mg for a bigger drop",
                    "DASH at 2,000 kcal: vegetables 4-5, fruit 4-5, low-fat dairy 2-3 servings a day",
                    "Sweets 5 or fewer a week"],
        "more": ["Vegetables and fruit", "Low-fat milk and dahi", "Whole grains"],
        "less": ["Salt, achar, papad, chips *", "Red meat (lean meat, chicken, fish 6 servings or less)"],
        "add": ["Nuts, seeds or legumes 4-5 times a week"],
        "links": ["DASH", "WHO"]},
    "Pregnancy (2nd/3rd trimester)": {
        "targets": ["Extra energy: about +340 kcal (2nd trimester) and +452 kcal (3rd trimester)",
                    "Iron 27 mg a day (RDA in pregnancy)", "No weight-loss diet *"],
        "more": ["Milk and dahi *", "Iron foods with vitamin C (kinnow, amrood, lemon)"],
        "less": ["Tea and coffee with meals *"],
        "add": ["Iron and folic acid tablets as the doctor advises *"],
        "links": ["PREG", "IRON"]},
    "Kidney disease (not on dialysis)": {
        "targets": ["Protein 0.55-0.6 g/kg a day (0.6-0.8 g/kg with diabetes)",
                    "Potassium, phosphorus and sodium: set for each patient from their blood tests",
                    "At least half the protein from milk, egg, chicken or fish *"],
        "more": ["Low-potassium vegetables and fruit: gobhi, lauki, kheera, apple, pear *"],
        "less": ["High-potassium foods when the blood test is high: banana, aloo, tamatar, palak *",
                 "High-phosphorus foods: cola, nuts, too much dairy *"],
        "add": ["Enough calories from starch and oil so protein is not burnt for energy *"],
        "links": ["KDOQI"]},
    "Heart disease (CVD)": {
        "targets": ["Little or no salt", "Minimise added sugar", "Fish at least 2 meals a week (not fried)"],
        "more": ["Fruit and vegetables", "Whole grains", "Daal, beans and nuts", "Low-fat dairy"],
        "less": ["Animal fats (ghee, butter) and tropical oils", "Ultra-processed food", "Red and processed meat"],
        "add": ["Liquid plant oils for cooking"],
        "links": ["AHA"]},
    "High cholesterol": {
        "targets": ["Little or no salt", "Minimise added sugar", "Saturated fat under 10% of calories"],
        "more": ["Whole grains, oats, daal and beans", "Fruit and vegetables", "Fish, not fried"],
        "less": ["Ghee, butter and fatty meat", "Fried and processed food"],
        "add": ["Liquid plant oils instead of animal fats", "Small handful of nuts *"],
        "links": ["AHA", "WHO"]},
    "PCOS": {
        "targets": ["No diet type is better than another: a healthy, balanced diet the patient can keep",
                    "If weight loss is the goal: a tailored calorie deficit",
                    "Activity 150-300 min a week (250+ for weight loss), strength 2 days a week"],
        "more": ["Foods from normal healthy-eating guidelines"],
        "less": ["Very strict or unbalanced diets", "Sugar and sweets *"],
        "add": ["Regular physical activity"],
        "links": ["PCOS"]},
    "Hypothyroidism": {
        "targets": ["Levothyroxine on an empty stomach; wait 30-60 min before eating or drinking",
                    "Calcium or iron tablets 4 hours apart from levothyroxine"],
        "more": ["A normal balanced diet *"],
        "less": ["Fibre and espresso coffee near the tablet time (they may reduce absorption)"],
        "add": ["Same time every day for the tablet *"],
        "links": ["THYROID"]},
    "Fatty liver (MASLD)": {
        "targets": ["Weight loss if overweight (7-10% helps most) *", "No alcohol"],
        "more": ["Mediterranean-style food: vegetables, daal, fish, nuts, plant oil"],
        "less": ["Sugar-sweetened drinks and red meat", "Sweets and fried food *"],
        "add": ["Regular physical exercise"],
        "links": ["EASL"]},
    "Anaemia (iron deficiency)": {
        "targets": ["Iron RDA: men 8 mg, women 19-50 years 18 mg, pregnancy 27 mg a day"],
        "more": ["Meat, chicken and fish (they also help absorb plant iron)", "Daal, chanay, palak, saag *"],
        "less": ["Calcium (milk, tablets) at the same meal as iron foods", "Tea or coffee with meals *"],
        "add": ["Vitamin C with meals: kinnow, amrood, lemon"],
        "links": ["IRON"]},
    "High uric acid (gout)": {
        "targets": ["Weight loss reduces flare-ups",
                    "Limiting alcohol, purines and fructose: limited evidence; do not blame the patient"],
        "more": ["Water *", "Low-fat milk and dahi *"],
        "less": ["Alcohol", "Red and organ meat (purines)", "Sugary drinks"],
        "add": ["Vitamin C tablets do not help"],
        "links": ["ACR"]},
    "Acidity / GERD": {
        "targets": ["Weight loss if overweight (strong recommendation)",
                    "No meals 2-3 hours before bed"],
        "more": ["Small meals *"],
        "less": ["The patient's own trigger foods", "Tobacco"],
        "add": ["Raise the head of the bed for night symptoms"],
        "links": ["ACG"]},
    "Cancer (general support)": {
        "targets": ["Energy 25-30 kcal per kg a day", "Protein 1.0-1.5 g per kg a day",
                    "Aim to stop weight loss; plan with the oncology team"],
        "more": ["Protein foods: milk, dahi, egg, chicken, fish, daal *"],
        "less": ["Calorie-cutting diets (weight loss is not offered) *"],
        "add": ["Small, frequent meals if appetite is low *"],
        "links": ["ESPEN"]},
}


def avoid_words(disease, goal="Keep weight"):
    """The exact words the diet chart and the recipes leave out for this condition (and goal)."""
    words = DISEASES[disease]["avoid"] + RECIPE_AVOID.get(disease, []) + GOAL_AVOID.get(goal, [])
    return sorted(set(words))


def mnt_card(disease, goal="Keep weight"):
    """Everything the MNT card shows. Lines ending in ' *' are our own reading (to be checked)."""
    card = MNT[disease]
    return {"targets": card["targets"], "more": card["more"], "less": card["less"], "add": card["add"],
            "avoid": avoid_words(disease, goal),
            "links": [LINKS[k] for k in card["links"]]}
