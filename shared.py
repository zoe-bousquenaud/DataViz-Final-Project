"""Streamlit helpers shared by the main dashboard and the five axis pages.

Only interface code here (cache, captions) because the analysis stays in logic.py.
"""
import streamlit as st

import logic

SOURCE = "source: Stack Overflow Developer Survey 2026"


@st.cache_data
def get_respondents():
    """The shared population (France, employed, EUR, €15k–€300k, n = 455), loaded once for every page."""
    return logic.load_respondents()


@st.cache_data
def get_survey():
    """The raw answers of every country (for the international axis), loaded once for every page."""
    return logic.load_survey()


def population_caption(n, extra=""):
    """The caption every figure needs: who, which year, how many respondents."""
    text = (f"Respondents living in France, employed, paid in euros, annual total compensation "
            f"€15k–€300k · 2026 · n = {n:,} · {SOURCE}")
    st.caption(f"{text} · {extra}" if extra else text)


def too_few(n, minimum=20):
    """Warn and stop the page when a selection is too small to give a salary."""
    if n < minimum:
        st.warning(f"Only {n} respondent(s) match these filters: too few to give a salary "
                   f"(minimum {minimum}). Widen the filters.")
        st.stop()