"""Axis 3 — Sector and employer. Owner: Flavien. Branch: axe_flavien.

Influence of the industry and of the company (size, type) on salaries, at comparable experience.
"""
import streamlit as st

from shared import get_respondents, population_caption

st.set_page_config(page_title="Axis 3 · Sector and employer", layout="wide")

people = get_respondents()

st.title("Sector and employer")
population_caption(len(people))
st.info("This axis is in progress.")
# TODO (Flavien): logic in logic_axis3.py (no Streamlit inside), then filters and views here.
