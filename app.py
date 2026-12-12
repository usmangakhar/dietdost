import streamlit as st

# Browser tab title and icon
st.set_page_config(page_title="DietDost", page_icon="🥗")

# Big heading and small heading
st.title("🥗 DietDost")
st.subheader("Your nutrition study helper")

# Disclaimer (always show this)
st.warning("For learning only, not medical advice.")

# A text box. Whatever the user types is saved in "name"
name = st.text_input("What is your name?")

# Only show the greeting after a name is typed
if name:
    st.success(f"Assalam o Alaikum, {name}! Welcome to DietDost.")

# List of upcoming features
st.markdown("### Coming soon")
st.markdown("- BMI, BMR and TDEE calculators")
st.markdown("- Pakistani food database")
st.markdown("- Diet chart generator")
st.markdown("- AI study assistant")