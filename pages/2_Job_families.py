"""Axis 2 — Job families. Owner: Loane. Branch: axe_loane.

Which job families earn the most (one family groups several roles), at comparable experience?
"""
import streamlit as st

from shared import get_respondents, population_caption

st.set_page_config(page_title="Axis 2 · Job families", layout="wide")

people = get_respondents()

st.title("Job families")
population_caption(len(people))
st.info("This axis is in progress.")
# TODO (Loane): logic in logic_axis2.py (no Streamlit inside), then filters and views here.