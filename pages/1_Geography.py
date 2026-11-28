"""Axis 1 — Geography. Owner: Julian. Branch: axe_julian

Known constraint: the 2026 survey records the country only, with no French region or city.
Regional pay cannot be measured: the question of this axis must be reframed before it starts.
"""
import streamlit as st

from shared import get_respondents, population_caption

st.set_page_config(page_title="Axis 1 · Geography", layout="wide")

people = get_respondents()

st.title("Geography")
population_caption(len(people))
st.info(
    "The 2026 survey records the country of residence only, with no French region or city: "
    "regional pay cannot be measured with these data. This axis is being reframed."
)
# TODO (Julian): reframed question, logic in logic_axis1.py (no Streamlit inside), filters and views here.