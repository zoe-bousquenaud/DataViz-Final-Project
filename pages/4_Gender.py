"""Axis 4 — Gender. Owner: Nina. Branch: axe_nina.

Pay gap between women and men, and whether it remains at comparable experience and role.
"""
import matplotlib.pyplot as plt
import streamlit as st

import logic
import logic_axis4
from shared import get_respondents, population_caption, too_few

st.set_page_config(page_title="Axis 4 · Gender", layout="wide")

people = get_respondents()

st.title("Gender and reported compensation")

with st.sidebar:
	st.subheader("Filters")
	bands = st.multiselect(
		"Years of professional experience",
		options=logic.EXPERIENCE_BANDS,
		placeholder="All experience levels",
		help="With no selection, respondents without a recorded experience band are included.",
	)
	levels = st.multiselect(
		"Level of responsibility",
		options=logic.RESPONSIBILITY_LEVELS,
		placeholder="All levels",
	)
	roles = st.multiselect(
		"Role",
		options=sorted(people["Role"].dropna().unique()),
		placeholder="All roles",
	)

selection = logic_axis4.filter_selection(people, bands, levels, roles)
population_caption(len(selection), "current selection")
too_few(len(selection))

summary = logic_axis4.gender_summary(selection)
gap = logic_axis4.median_gap(selection)

st.caption(
	"Annual total compensation before tax, self-reported by survey volunteers. "
	"These results describe respondents, not all tech professionals in France."
)

overview, profiles, data = st.tabs(["Overview", "Comparable profiles", "Data"])

with overview:
	st.subheader("Reported compensation by gender response")
	if gap is not None:
		gap_column, interval_column = st.columns(2)
		gap_column.metric(
			"Median difference: women minus men",
			f"{gap['gap']:+,.0f} €",
			help="Difference between the two group medians, not an adjusted pay gap.",
		)
		interval_column.metric(
			"95% bootstrap interval",
			f"{gap['lower']:+,.0f} € to {gap['upper']:+,.0f} €",
			help="Percentile interval from 4,000 resamples within each group.",
		)
		st.caption(
			f"Women: n = {gap['women_n']:,} · Men: n = {gap['men_n']:,}. "
			"Other gender responses and missing answers are not included in this difference."
		)
		if gap["small_group"]:
			st.warning("At least one comparison group has fewer than 20 respondents; interpret the difference cautiously.")
	else:
		st.info("The women-minus-men difference is hidden because at least one group has fewer than 10 respondents.")

	shown = summary.dropna(subset=["median"])
	if shown.empty:
		st.info("No gender response group has enough respondents to show a median.")
	else:
		fig, ax = plt.subplots(figsize=(9, max(2.8, len(shown) * 0.75)), layout="constrained")
		positions = range(len(shown))
		colours = ["#BDBDBD" if small else "#C2410C" for small in shown["small_group"]]
		ax.barh(positions, shown["median"] / 1000, color=colours, height=0.55)
		ax.errorbar(
			shown["median"] / 1000,
			positions,
			xerr=[(shown["median"] - shown["q1"]) / 1000, (shown["q3"] - shown["median"]) / 1000],
			fmt="none", ecolor="#1A2331", capsize=3,
		)
		ax.set_yticks(list(positions), [f"{row.Gender} (n = {row.respondents})" for row in shown.itertuples()])
		ax.invert_yaxis()
		ax.set_xlabel("Annual compensation (€ thousands)")
		ax.spines[["top", "right", "left"]].set_visible(False)
		st.pyplot(fig)
		plt.close(fig)
		population_caption(
			len(selection),
			"bars: median; whiskers: Q1–Q3 · groups below 10 hidden; grey: fewer than 20",
		)

	st.caption(
		"Gender responses are shown as recorded, including non-binary and non-disclosure responses. "
		"The raw difference does not account for differences in experience, role or responsibility."
	)

with profiles:
	st.subheader("Women and men within comparable groups")
	st.write(
		"Compare respondents within the same experience band, role, or both. "
		"These comparisons remain descriptive and do not establish the cause of any difference."
	)
	grouping = st.radio(
		"Compare within",
		["Experience", "Role", "Role and experience"],
		horizontal=True,
	)
	dimensions = {
		"Experience": ["experience_band"],
		"Role": ["Role"],
		"Role and experience": ["Role", "experience_band"],
	}[grouping]
	comparison = logic_axis4.comparable_groups(selection, dimensions)
	if comparison.empty:
		st.info("No group contains both women and men in this selection.")
	else:
		if comparison["gap"].notna().sum() == 0:
			st.info("No group has at least 10 women and 10 men, so no difference can be displayed.")
		st.dataframe(
			comparison,
			hide_index=True,
			column_config={
				"Role": "Role",
				"experience_band": "Experience (years)",
				"women_n": "Women · n",
				"men_n": "Men · n",
				"women_median": st.column_config.NumberColumn("Women median (€)", format="%.0f"),
				"men_median": st.column_config.NumberColumn("Men median (€)", format="%.0f"),
				"gap": st.column_config.NumberColumn("Women − men (€)", format="%.0f"),
				"small_group": st.column_config.CheckboxColumn("Either group under 20"),
			},
		)
	population_caption(
		len(selection),
		"only groups with both women and men; medians hidden below 10 per group, differences require 10 in each",
	)
	st.caption("Respondents without the selected role or experience information are excluded from that grouping.")

with data:
	st.subheader("Gender response summary")
	st.dataframe(
		summary,
		hide_index=True,
		column_config={
			"Gender": "Recorded response",
			"respondents": "Respondents",
			"median": st.column_config.NumberColumn("Median (€)", format="%.0f"),
			"q1": st.column_config.NumberColumn("Q1 (€)", format="%.0f"),
			"q3": st.column_config.NumberColumn("Q3 (€)", format="%.0f"),
			"small_group": st.column_config.CheckboxColumn("Under 20"),
		},
	)
	population_caption(len(selection), "median and quartiles hidden below 10 respondents")
