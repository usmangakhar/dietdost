# app.py
# UI only. All the math lives in calculators.py.
import streamlit as st
from calculators import calculate_bmi, bmi_category
from calculators import calculate_bmr, calculate_tdee, ACTIVITY_LEVELS
from calculators import calculate_ibw, calculate_protein, PROTEIN_NEEDS

# Browser tab title, icon, and layout
st.set_page_config(page_title="DietDost", page_icon="🥗", layout="centered")

# Load our CSS file so the app looks nicer
with open("style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Green banner (HTML inside Streamlit)
st.markdown("""
<div class="hero">
  <h1>🥗 DietDost</h1>
  <p>Your nutrition study helper</p>
</div>
""", unsafe_allow_html=True)

# Disclaimer (always show this)
st.warning("For learning only, not medical advice.")

# ---- Your details (used by all calculators) ----
st.subheader("👤 Your details")
col1, col2 = st.columns(2)       # two columns side by side
with col1:
    weight = st.number_input("Weight (kg)", min_value=1.0, max_value=300.0, value=60.0)
    height = st.number_input("Height (cm)", min_value=50.0, max_value=250.0, value=165.0)
with col2:
    age = st.number_input("Age (years)", min_value=10, max_value=100, value=25)
    gender = st.radio("Gender", ["Male", "Female"], horizontal=True)

# ---- One tab per calculator ----
tab1, tab2, tab3, tab4 = st.tabs(["⚖️ BMI", "🔥 BMR & TDEE", "🎯 Ideal Weight", "🥚 Protein"])

with tab1:
    bmi = calculate_bmi(weight, height)
    c1, c2 = st.columns(2)
    c1.metric("BMI", bmi)
    c2.metric("Category", bmi_category(bmi))
    st.markdown('<p class="note">BMI = weight (kg) ÷ height (m)². '
                'WHO categories. For South Asians, WHO also suggests lower cut-offs '
                '(normal 18.5–22.9, overweight 23–24.9, obese 25+).</p>', unsafe_allow_html=True)

with tab2:
    formula = st.radio("BMR formula", ["Mifflin-St Jeor", "Harris-Benedict"], horizontal=True)
    activity = st.selectbox("Activity level", list(ACTIVITY_LEVELS.keys()))
    bmr = calculate_bmr(weight, height, age, gender, formula)
    tdee = calculate_tdee(bmr, activity)
    c1, c2 = st.columns(2)
    c1.metric("BMR (at rest)", f"{bmr} kcal")
    c2.metric("TDEE (per day)", f"{tdee} kcal")

with tab3:
    ibw_formula = st.radio("Formula", ["Devine", "Hamwi"], horizontal=True)
    ibw = calculate_ibw(height, gender, ibw_formula)
    difference = round(weight - ibw, 1)
    c1, c2 = st.columns(2)
    c1.metric("Ideal body weight", f"{ibw} kg")
    c2.metric("You vs ideal", f"{difference:+} kg")
    st.markdown('<p class="note">Made for people 5 ft (152 cm) or taller.</p>',
                unsafe_allow_html=True)

with tab4:
    group = st.selectbox("Group", list(PROTEIN_NEEDS.keys()))
    protein = calculate_protein(weight, group)
    st.metric("Protein need", f"{protein} g/day")
    st.markdown(f'<p class="note">{PROTEIN_NEEDS[group]} g per kg of body weight</p>',
                unsafe_allow_html=True)

# Footer
st.markdown('<div class="footer">DietDost · Made for UAF nutrition students · '
            'For learning only, not medical advice</div>', unsafe_allow_html=True)
