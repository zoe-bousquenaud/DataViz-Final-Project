import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

import logic
from shared import get_respondents

st.set_page_config(page_title="Tech salaries · France 2026", layout="wide")

MIN_RESPONDENTS = 20

GREY, LIGHT, ACCENT, INK, MUTED = "#BDBDBD", "#E5E5E5", "#C2410C", "#1A2331", "#666666"

people = get_respondents()

st.session_state.reruns = st.session_state.get("reruns", 0) + 1

if "filters_version" not in st.session_state:
    st.session_state.filters_version = 0


def reset_filters():
    """Callback of the reset button: it runs before the next rerun draws the widgets."""
    st.session_state.filters_version += 1


def euros(value):
    """€54,000 -> '€54k'; None -> '—' (indicator that cannot be computed)."""
    if value is None:
        return "—"
    text = f"€{abs(value) / 1000:,.1f}k".replace(".0k", "k")
    return f"-{text}" if value < 0 else text


st.title("Price a profile on seniority first")
st.caption(
    "Respondents living in France, employed, paid in euros, "
    "annual total compensation between €15,000 and €300,000 (n = 455) · "
    "2026 · source: Stack Overflow Developer Survey 2026"
)

BANDS = logic.EXPERIENCE_BANDS
version = st.session_state.filters_version

with st.sidebar:
    st.subheader("Filters")
    first_band, last_band = st.select_slider(
        "Years of professional experience",
        options=BANDS,
        value=(BANDS[0], BANDS[-1]),
        help="Years of professional work experience (WorkExp), grouped in five bands.",
        key=f"experience_{version}",
    )
    levels = st.multiselect(
        "Level of responsibility",
        options=logic.RESPONSIBILITY_LEVELS,
        default=[],
        placeholder="All levels",
        help=(
            "Individual contributor: no senior title and no team. "
            "Senior / staff contributor: senior or staff-level individual role. "
            "Manager: people manager, or both manager and contributor."
        ),
        key=f"levels_{version}",
    )
    st.button("Reset filters", on_click=reset_filters)

    st.divider()
    st.subheader("About")
    st.write(
        "Interactive version of the salary brief. For a given tech profile in France, "
        "what annual salary do respondents report, and which factors make it vary the most? "
        "Figures describe survey volunteers, not all developers in France."
    )
    st.caption(f"Script reruns in this session: {st.session_state.reruns}")

bands = BANDS[BANDS.index(first_band): BANDS.index(last_band) + 1]
if bands == BANDS:
    bands = []

selection = logic.filter_respondents(people, bands, levels)

if len(selection) < MIN_RESPONDENTS:
    st.warning(
        f"Only {len(selection)} respondent(s) match these filters: too few to give a salary "
        f"(minimum {MIN_RESPONDENTS}). Widen the filters or click Reset filters."
    )
    st.stop()

kpis = logic.compute_kpis(selection)
overall = logic.compute_kpis(people)
by_experience = logic.salary_by_experience(selection)

finding, explore, data = st.tabs(["The finding", "Explore", "Data"])

with finding:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Respondents", f"{kpis['respondents']:,}")
    is_filtered = len(selection) < len(people)
    c2.metric(
        "Median salary",
        euros(kpis["median"]),
        delta=f"{(kpis['median'] - overall['median']) / 1000:+.1f}k vs all France" if is_filtered else None,
        help="Annual total compensation before taxes (salary, bonuses, perks).",
    )
    c3.metric("Middle half (Q1–Q3)", f"{euros(kpis['q1'])} – {euros(kpis['q3'])}",
              help="Half of the respondents of the selection earn between these two amounts.")
    c4.metric("Gap 20+ vs 0–2 years", euros(kpis["experience_gap"]),
              help=f"Difference of medians; '—' when one of the two bands has fewer than {logic.MIN_N_SHOWN} respondents.")

    if kpis["experience_gap"] is not None:
        title = (f"One median of {euros(kpis['median'])} hides a gap of {euros(kpis['experience_gap'])} "
                 "between the first two years and 20+ years")
    else:
        title = "Median salary by experience band"

    shown = by_experience.dropna(subset=["median"])
    x = np.arange(len(shown))
    colours = [
        LIGHT if row.small_group else (ACCENT if row.experience_band in ("0-2", "20+") else GREY)
        for row in shown.itertuples()
    ]
    fig, ax = plt.subplots(figsize=(10, 4.2), layout="constrained")
    bars = ax.bar(x, shown["median"] / 1000, 0.62, color=colours)
    ax.bar_label(bars, labels=[euros(v) for v in shown["median"]], padding=-18,
                 fontsize=10, fontweight="bold", color=INK)
    pad = (len(BANDS) - len(shown)) / 2
    ax.set_xlim(-0.5 - pad, len(shown) - 0.5 + pad)
    ax.set_ylim(0, shown["median"].max() / 1000 * 1.12)
    for xi, row in zip(x, shown.itertuples()):
        label = f"n = {row.respondents}" + (" (small)" if row.small_group else "")
        ax.text(xi, 1.5, label, ha="center", fontsize=8.5, color=INK)
    ax.axhline(kpis["median"] / 1000, color=INK, linewidth=1, linestyle="--")
    ax.text(ax.get_xlim()[0] + 0.05, kpis["median"] / 1000 + 1.5, f"Median of the selection: {euros(kpis['median'])}",
            fontsize=9, color=INK)
    ax.set_xticks(x, [f"{b} years" for b in shown["experience_band"]])
    ax.set_yticks([])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK)
    st.pyplot(fig)
    st.caption(
        f"{kpis['respondents']:,} respondents in the selection · bars: median salary per experience band · "
        f"bands under {logic.MIN_N_SHOWN} respondents not drawn, under {logic.MIN_N_RELIABLE} in light grey · "
        "source: Stack Overflow Developer Survey 2026, France, employed, paid in euros, €15k–€300k"
    )

with explore:
    # Figure 2 of the brief: responsibility within the same experience band
    grid = logic.salary_grid(selection)
    medians = grid.pivot(index="experience_band", columns="responsibility", values="median").reindex(index=BANDS)
    counts = grid.pivot(index="experience_band", columns="responsibility", values="respondents").reindex(index=BANDS)
    medians = medians.dropna(axis=1, how="all")
    if len(selection) == len(people):
        st.subheader("After ten years, the median of individual contributors barely moves; "
                     "seniors and managers keep rising")
    else:
        st.subheader("Median salary by experience and level of responsibility")
    if medians.empty:
        st.info(f"No cell has at least {logic.MIN_N_SHOWN} respondents in this selection.")
    else:
        line_colours = {"Individual contributor": GREY, "Senior / staff contributor": INK, "Manager": ACCENT}
        x = np.arange(len(BANDS))
        fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
        for level in medians.columns:
            values = medians[level] / 1000
            colour = line_colours[level]
            ax.plot(x, values.to_numpy(), marker="o", linewidth=2.5, markersize=7, color=colour)
            last = values.last_valid_index()
            ax.text(x[BANDS.index(last)] + 0.12, values[last], level, fontsize=9.5, fontweight="bold", va="center",
                    color=MUTED if level == "Individual contributor" else colour)
            offset = 9 if level == "Manager" else -11
            for xi, band in zip(x, BANDS):
                if pd.notna(values[band]):
                    ax.annotate(f"{euros(values[band] * 1000)} · n={int(counts.loc[band, level])}",
                                (xi, values[band]), xytext=(0, offset), textcoords="offset points",
                                ha="center", va="bottom" if offset > 0 else "top", fontsize=7.5, color=MUTED)
        ax.set_xticks(x, [f"{band} years" for band in BANDS], fontsize=10)
        ax.set_xlim(-0.3, len(BANDS) + 0.6)
        low, high = medians.min().min() / 1000, medians.max().max() / 1000
        ax.set_ylim(low - 10, high + 8)
        ax.yaxis.set_major_formatter(lambda value, _: f"€{value:.0f}k")
        ax.grid(axis="y", color="#EEEEEE")
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
        ax.tick_params(axis="y", colors=MUTED, labelsize=8)
        ax.set_xlabel("Professional experience", color=MUTED, fontsize=9)
        st.pyplot(fig)
        plt.close(fig)
        st.caption(
            f"{int(counts.sum().sum()):,} respondents in the selection with a known experience and responsibility · "
            f"lines: median per experience band × responsibility level · cells under {logic.MIN_N_SHOWN} respondents "
            "hidden · manager = people manager or both manager and contributor · "
            "source: Stack Overflow Developer Survey 2026, France, employed, paid in euros, €15k–€300k"
        )

    st.subheader("Experience is an anchor, not a price: salary ranges overlap between bands")
    spread = by_experience.dropna(subset=["median"])
    if spread.empty:
        st.info(f"No experience band has at least {logic.MIN_N_SHOWN} respondents in this selection.")
    else:
        fig, ax = plt.subplots(figsize=(9, 0.7 * len(spread) + 1.2))
        ys = np.arange(len(spread))[::-1]
        for y, (_, row) in zip(ys, spread.iterrows()):
            ax.hlines(y, row["p10"] / 1000, row["p90"] / 1000, color=LIGHT, linewidth=8)
            ax.hlines(y, row["q1"] / 1000, row["q3"] / 1000, color=GREY, linewidth=8)
            ax.plot(row["median"] / 1000, y, "o", color=ACCENT, markersize=9, zorder=3)
            ax.text(row["p90"] / 1000 + 2, y,
                    f"middle half €{row['q1'] / 1000:.0f}k–{row['q3'] / 1000:.0f}k  (n = {row['respondents']})",
                    va="center", fontsize=8.5, color=MUTED)
        ax.set_yticks(ys, [f"{band} years" for band in spread["experience_band"]], fontsize=10)
        ax.xaxis.set_major_formatter(lambda value, _: f"€{value:.0f}k")
        ax.set_xlim(10, spread["p90"].max() / 1000 * 1.45)
        ax.grid(axis="x", color="#EEEEEE")
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0, colors=MUTED)
        for xpos, label, colour in [(0.0, "● median", ACCENT), (0.11, "▬ middle half (Q1–Q3)", "#8A8A8A"),
                                    (0.33, "▬ 10th–90th percentile", "#B0B0B0")]:
            ax.text(xpos, 1.02, label, transform=ax.transAxes, fontsize=9, color=colour, fontweight="bold")
        st.pyplot(fig)
        plt.close(fig)
        st.caption(
            f"{int(spread['respondents'].sum()):,} respondents in the selection with a known experience · "
            f"bands under {logic.MIN_N_SHOWN} respondents not drawn · "
            "source: Stack Overflow Developer Survey 2026, France, employed, paid in euros, €15k–€300k"
        )

with data:
    st.dataframe(
        by_experience,
        hide_index=True,
        column_config={
            "experience_band": "Experience (years)",
            "respondents": "Respondents",
            "median": st.column_config.NumberColumn("Median (€)", format="%.0f"),
            "q1": st.column_config.NumberColumn("Q1 (€)", format="%.0f"),
            "q3": st.column_config.NumberColumn("Q3 (€)", format="%.0f"),
            "p10": st.column_config.NumberColumn("P10 (€)", format="%.0f"),
            "p90": st.column_config.NumberColumn("P90 (€)", format="%.0f"),
            "small_group": st.column_config.CheckboxColumn(f"Under {logic.MIN_N_RELIABLE}"),
        },
    )