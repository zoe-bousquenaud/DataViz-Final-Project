"""Axis 4 — Gender. Owner: Nina. Branch: axe_nina.

Pay gap between women and men, and whether it remains at comparable experience and role.
"""
import streamlit as st

from shared import get_respondents, population_caption

st.set_page_config(page_title="Axis 4 · Gender", layout="wide")

people = get_respondents()

st.title("Gender")
population_caption(len(people))
st.info("This axis is in progress.")
# TODO (Nina): logic in logic_axis4.py (no Streamlit inside), then filters and views here.