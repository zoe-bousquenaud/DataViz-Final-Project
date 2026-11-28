import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import logic

st.set_page_config(page_title="Tech salaries · France 2026", layout="wide")

# Below this number of respondents, the app warns and draws nothing (reasoning in DECISIONS.md, section 5)
MIN_RESPONDENTS = 20

# Visual identity of the brief: grey for context, one accent colour for the message
GREY, LIGHT, ACCENT, INK, MUTED = "#BDBDBD", "#E5E5E5", "#C2410C", "#1A2331", "#666666"


@st.cache_data
def get_respondents():
    """The population of the brief, loaded once and reused by every rerun."""
    return logic.load_respondents()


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

# ---------------------------------------------------------------------------
# Safeguard: too few respondents, warn and stop (nothing below is drawn)
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# Tab 1: indicators and the key figure of the brief
# ---------------------------------------------------------------------------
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

    # The title only claims what the selection supports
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
    # Values written inside the top of the bars, so they never collide with the median line
    ax.bar_label(bars, labels=[euros(v) for v in shown["median"]], padding=-18,
                 fontsize=10, fontweight="bold", color=INK)
    # Same bar width whatever the number of bands: the axis always has room for five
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

# ---------------------------------------------------------------------------
# Tab 2: explore the grid experience x responsibility (question 2 of the reader)
# ---------------------------------------------------------------------------
with explore:
    st.subheader("Median salary by experience and level of responsibility")
    grid = logic.salary_grid(selection)
    lines = grid.pivot(index="experience_band", columns="responsibility", values="median")
    lines = lines.reindex(index=BANDS).dropna(axis=1, how="all")
    st.line_chart(lines, x_label="Years of experience", y_label="Median salary (€)")
    counts = grid.pivot(index="experience_band", columns="responsibility", values="respondents")
    st.caption(f"Respondents per cell (medians hidden below {logic.MIN_N_SHOWN}):")
    st.dataframe(counts.reindex(index=BANDS))

# ---------------------------------------------------------------------------
# Tab 3: the table behind the key figure
# ---------------------------------------------------------------------------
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
