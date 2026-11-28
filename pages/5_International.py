"""Axis 5 — International. Owner: Zoé. Branch: axe_zoe.

At the same experience and profile, how do salaries differ between countries?
Uses all countries and ConvertedCompYearly (USD), so it needs its own population.
"""
import streamlit as st

from shared import get_survey

st.set_page_config(page_title="Axis 5 · International", layout="wide")

survey = get_survey()

st.title("International")
st.caption(f"All respondents of the survey · 2026 · n = {len(survey):,} · source: Stack Overflow Developer Survey 2026")
st.info("Population to define: which countries, employed only, salary bounds in USD (ConvertedCompYearly).")
# TODO (Zoé): write the population of this axis in logic_axis5.py (no Streamlit inside), then the filters and views here.