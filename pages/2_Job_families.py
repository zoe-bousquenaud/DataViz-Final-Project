"""Axis 2 — Best-paid job families, at comparable experience. Owner: Loane. Branch: axe-loane

Display only: every calculation is in logic_axis2.py (no Streamlit there).
Same layout as the main dashboard (app.py): filters in the sidebar with a reset button,
three tabs (The finding / Explore / Data), three Matplotlib figures in the shared palette,
and the population under every figure.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

import logic
import logic_axis2
from shared import get_respondents, population_caption, too_few

st.set_page_config(page_title="Axis 2 · Job families", layout="wide")

# Palette and helpers of the main dashboard (app.py)
GREY, LIGHT, ACCENT, INK, MUTED = "#BDBDBD", "#E5E5E5", "#C2410C", "#1A2331", "#666666"
BANDS = logic.EXPERIENCE_BANDS


def euros(value):
    """€54,000 -> '€54k'; None -> '—' (indicator that cannot be computed)."""
    if value is None or pd.isna(value):
        return "—"
    text = f"€{abs(value) / 1000:,.1f}k".replace(".0k", "k")
    return f"-{text}" if value < 0 else text


def signed(value):
    """Signed amount, e.g. '+€9.5k' or '-€3k'."""
    return "—" if value is None or pd.isna(value) else ("+" if value >= 0 else "") + euros(value)


def clean(ax, keep_left=False):
    sides = ("top", "right") if keep_left else ("top", "right", "left")
    for side in sides:
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0, colors=MUTED)


def reset_filters():
    """Callback of the reset button: it runs before the next rerun draws the widgets."""
    st.session_state.axis2_filters_version += 1


if "axis2_filters_version" not in st.session_state:
    st.session_state.axis2_filters_version = 0
version = st.session_state.axis2_filters_version

population = logic_axis2.prepare_axis2(get_respondents())

st.title("Best-paid tech job families, at comparable experience")
st.caption(
    "Respondents living in France, employed, paid in euros, annual total compensation between €15,000 and "
    f"€300,000 (n = {len(population):,}) · 2026 · source: Stack Overflow Developer Survey 2026"
)

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.subheader("Filters")
    first_band, last_band = st.select_slider(
        "Years of professional experience",
        options=BANDS,
        value=(BANDS[0], BANDS[-1]),
        help="Years of professional work experience (WorkExp), grouped in five bands.",
        key=f"axis2_experience_{version}",
    )
    families = st.multiselect(
        "Job families",
        options=logic_axis2.FAMILY_ORDER,
        default=[],
        placeholder="All families",
        help="A family groups several survey roles: see the Data tab for the mapping.",
        key=f"axis2_families_{version}",
    )
    family = st.selectbox(
        "Compare this family…",
        options=logic_axis2.FAMILY_ORDER,
        index=logic_axis2.FAMILY_ORDER.index("Data & AI"),
        key=f"axis2_family_{version}",
    )
    others = [f for f in logic_axis2.FAMILY_ORDER if f != family]
    default_reference = logic_axis2.REFERENCE_FAMILY if logic_axis2.REFERENCE_FAMILY in others else others[0]
    reference = st.selectbox(
        "…with this one",
        options=others,
        index=others.index(default_reference),
        key=f"axis2_reference_{version}",
    )
    st.button("Reset filters", on_click=reset_filters)

    st.divider()
    st.subheader("About")
    st.write(
        "Which job families report the highest salaries, and does the ranking hold when respondents with the "
        "same experience are compared? For the recruiter: which profiles call for a higher offer, beyond "
        "seniority. Figures describe survey volunteers, not all developers in France."
    )

bands = BANDS[BANDS.index(first_band): BANDS.index(last_band) + 1]
if bands == BANDS:
    bands = []
selection = logic_axis2.filter_selection(population, families, bands)
too_few(len(selection))

filters_text = (f"experience: {', '.join(bands) if bands else 'all bands'} · "
                f"families: {', '.join(families) if families else 'all families'}")
kpis = logic_axis2.compute_axis_kpis(selection, family, reference)
band_gaps, overall = logic_axis2.gap_at_equal_experience(selection, family, reference)
by_family = logic_axis2.salary_by_family(selection)

finding, explore, data = st.tabs(["The finding", "Explore", "Data"])

# ------------------------------------------------------------------ tab 1: the finding
with finding:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Respondents", f"{kpis['respondents']:,}", help="Classified in a job family, after the filters.")
    c2.metric("Median salary", euros(kpis["median"]),
              help="Annual total compensation before taxes (salary, bonuses, perks).")
    c3.metric(f"Raw gap, {family} vs {reference}", signed(kpis["raw_gap"]),
              help=f"Median of {family} minus median of {reference}, all experience levels mixed: "
                   f"{euros(kpis['median_family'])} vs {euros(kpis['median_reference'])}. '—' when a family has "
                   f"fewer than {logic.MIN_N_SHOWN} respondents.")
    c4.metric("Gap at equal experience", signed(overall["gap_eur"]),
              help="Average of the gaps measured inside each experience band where both families have at least "
                   f"{logic.MIN_N_SHOWN} respondents, weighted by band size.")
    if overall["gap_eur"] is not None:
        st.caption(f"Gap at equal experience: 95% bootstrap interval {signed(overall['ci_low'])} to "
                   f"{signed(overall['ci_high'])}, from {overall['respondents']} respondents in the bands "
                   f"{', '.join(overall['bands_used'])}.")
    else:
        st.caption(f"{family} and {reference} cannot be compared at equal experience: no band has at least "
                   f"{logic.MIN_N_SHOWN} respondents in both families.")

    # Figure 1: median and interquartile range per family
    shown = by_family.dropna(subset=["median"]).sort_values("median")
    if shown.empty:
        st.info(f"No job family has at least {logic.MIN_N_SHOWN} respondents in this selection.")
    else:
        if kpis["raw_gap"] is not None and overall["gap_eur"] is not None:
            title = (f"{family} reports {signed(kpis['raw_gap'])} vs {reference} overall, "
                     f"{signed(overall['gap_eur'])} at equal experience")
        else:
            title = "Median salary by job family"
        colours = [ACCENT if row.job_family == family else (LIGHT if row.small_group else GREY)
                   for row in shown.itertuples()]
        y = np.arange(len(shown))
        fig, ax = plt.subplots(figsize=(10, 0.75 * len(shown) + 1.4), layout="constrained")
        ax.barh(y, shown["median"] / 1000, 0.6, color=colours)
        ax.hlines(y, shown["q1"] / 1000, shown["q3"] / 1000, color=INK, linewidth=1.5)
        for yi, row in zip(y, shown.itertuples()):
            label = f"{euros(row.median)} · n = {row.respondents}" + (" (small)" if row.small_group else "")
            ax.text(row.q3 / 1000 + 1.5, yi, label, va="center", fontsize=9, color=INK)
        ax.set_yticks(y, shown["job_family"], fontsize=10)
        ax.set_xlim(0, shown["q3"].max() / 1000 * 1.35)
        ax.xaxis.set_major_formatter(lambda value, _: f"€{value:.0f}k")
        clean(ax)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK)
        st.pyplot(fig)
        plt.close(fig)
        population_caption(int(by_family["respondents"].sum()),
                           f"{filters_text} · bars: median per job family, all experience levels mixed · "
                           f"lines: middle half (Q1–Q3) · families under {logic.MIN_N_SHOWN} respondents not drawn, "
                           f"under {logic.MIN_N_RELIABLE} in light grey")

# ------------------------------------------------------------------ tab 2: explore
with explore:
    st.subheader("Median salary by experience and job family")
    grid = logic_axis2.salary_by_family_and_band(selection)
    lines = grid.pivot(index="experience_band", columns="job_family", values="median").reindex(index=BANDS)
    lines = lines.dropna(how="all").dropna(axis=1, how="all")
    if lines.empty:
        st.info(f"No experience band × family has at least {logic.MIN_N_SHOWN} respondents in this selection.")
    else:
        fig, ax = plt.subplots(figsize=(10, 4.2), layout="constrained")
        x = np.arange(len(lines))
        for name in lines.columns:
            colour = ACCENT if name == family else (INK if name == reference else GREY)
            ax.plot(x, lines[name] / 1000, marker="o", linewidth=2.2, color=colour, label=name)
            last = lines[name].last_valid_index()
            ax.text(x[list(lines.index).index(last)] + 0.08, lines.loc[last, name] / 1000, name,
                    va="center", fontsize=9, color=colour if colour != GREY else MUTED, fontweight="bold")
        ax.set_xticks(x, [f"{b} years" for b in lines.index])
        ax.set_xlim(-0.3, len(x) + 0.9)
        ax.yaxis.set_major_formatter(lambda value, _: f"€{value:.0f}k")
        ax.grid(axis="y", color="#EEEEEE")
        ax.set_axisbelow(True)
        clean(ax)
        st.pyplot(fig)
        plt.close(fig)
        population_caption(int(grid["respondents"].sum()),
                           f"{filters_text} · lines: median per experience band and family; points missing where a "
                           f"cell has fewer than {logic.MIN_N_SHOWN} respondents")
        counts = grid.pivot(index="experience_band", columns="job_family", values="respondents").reindex(index=BANDS)
        st.caption(f"Respondents per cell (medians hidden below {logic.MIN_N_SHOWN}, cautious below {logic.MIN_N_RELIABLE}):")
        st.dataframe(counts.dropna(how="all").fillna(0).astype(int))

    shares, counts = logic_axis2.experience_mix(selection)
    if family in shares.index and reference in shares.index:
        early = shares[["0-2", "3-5"]].sum(axis=1)
        st.caption(f"Why experience must be held equal: {early[family]:.0%} of {family} respondents have 0–5 years "
                   f"of experience, against {early[reference]:.0%} in {reference}. Families with a different mix of "
                   "experience cannot be compared on their raw medians alone.")

    st.subheader("Compare the roles inside a family")
    available = [f for f in logic_axis2.FAMILY_ORDER if f in set(selection["job_family"].dropna().astype(str))]
    chosen = st.selectbox("Job family", options=available,
                          index=available.index(family) if family in available else 0,
                          key=f"axis2_roles_{version}")
    jobs = logic_axis2.salary_by_job(selection, chosen)
    drawable = jobs.dropna(subset=["median"]).sort_values("median")
    if drawable.empty:
        st.info(f"No role of this family has at least {logic.MIN_N_SHOWN} respondents in this selection.")
    else:
        in_family = selection.loc[selection["job_family"].eq(chosen)]
        values = [in_family.loc[in_family["Role"].eq(role), "salary_eur"].to_numpy() / 1000 for role in drawable["Role"]]
        labels = [f"{row.Role} (n = {row.respondents}{', small' if row.small_group else ''})"
                  for row in drawable.itertuples()]
        fig, ax = plt.subplots(figsize=(10, 0.6 * len(drawable) + 1.4), layout="constrained")
        boxes = ax.boxplot(values, orientation="horizontal", patch_artist=True, showfliers=False, widths=0.55,
                           tick_labels=labels, medianprops={"color": ACCENT, "linewidth": 2.2},
                           whiskerprops={"color": MUTED}, capprops={"color": MUTED})
        for box, row in zip(boxes["boxes"], drawable.itertuples()):
            box.set_facecolor(LIGHT if row.small_group else GREY)
            box.set_edgecolor(MUTED)
        ax.xaxis.set_major_formatter(lambda value, _: f"€{value:.0f}k")
        ax.grid(axis="x", color="#EEEEEE")
        ax.set_axisbelow(True)
        clean(ax)
        ax.set_title(f"Salary distribution by role · {chosen}", loc="left", fontsize=12, fontweight="bold", color=INK)
        st.pyplot(fig)
        plt.close(fig)
        population_caption(int(drawable["respondents"].sum()),
                           f"{filters_text} · boxes: middle half (Q1–Q3), orange line: median, whiskers: up to 1.5 × "
                           f"the interquartile range, outliers not drawn · roles under {logic.MIN_N_SHOWN} respondents "
                           f"not drawn, under {logic.MIN_N_RELIABLE} in light grey · experience not held equal here")
        if chosen == "Software engineering":
            st.caption("Architects are mostly senior respondents: their higher median reflects experience as much as the role.")

# ------------------------------------------------------------------ tab 3: data
with data:
    euro_columns = {c: st.column_config.NumberColumn(f"{c.upper() if c.startswith('q') else c.capitalize()} (€)", format="%.0f")
                    for c in ["median", "q1", "q3"]}
    st.markdown("**Salary by job family, all selected experience levels**")
    st.dataframe(by_family, hide_index=True, column_config={
        "job_family": "Job family", "respondents": "Respondents", **euro_columns,
        "small_group": st.column_config.CheckboxColumn(f"Under {logic.MIN_N_RELIABLE}")})

    st.markdown(f"**Gap {family} − {reference}, band by band**")
    st.dataframe(band_gaps, hide_index=True, column_config={
        "experience_band": "Experience (years)", "family_n": f"{family} n", "reference_n": f"{reference} n",
        "gap_eur": st.column_config.NumberColumn("Gap (€)", format="%+.0f"),
        "ci_low": st.column_config.NumberColumn("Interval low (€)", format="%+.0f"),
        "ci_high": st.column_config.NumberColumn("Interval high (€)", format="%+.0f"),
        "used": st.column_config.CheckboxColumn("Enough respondents")})

    st.markdown("**From survey roles to job families**")
    st.dataframe(logic_axis2.role_mapping_table(population), hide_index=True, column_config={
        "job_family": "Job family", "Role": "Survey role", "respondents": "Respondents", "reason": "Why not classified"})

    st.markdown("**How many respondents each family covers** (whole population, before the filters)")
    st.dataframe(logic_axis2.family_coverage(population), hide_index=True, column_config={
        "group": "Job family", "respondents": "Respondents",
        "share": st.column_config.NumberColumn("Share", format="percent")})

    st.markdown(
        f"""
**Method and limits**

- Salaries are compared with the median and the middle half (Q1–Q3); statistics are hidden below
  {logic.MIN_N_SHOWN} respondents and flagged below {logic.MIN_N_RELIABLE}.
- The gap at equal experience compares families inside each experience band, then averages the band gaps
  weighted by band size; 95% intervals come from a bootstrap (2,000 resamples, fixed seed).
- Only tech job families are compared. Management roles (engineering managers, executives, product and project
  managers, founders) are left out: the level of responsibility is studied in the main dashboard. Research and
  teaching roles (academic researchers, educators) are left out too: they are not tech jobs a recruiter places.
  Very small roles are left out as well. The Data tab lists every role and why it is classified or not.
- Data & AI and Infrastructure, cloud & security have fewer than 20 respondents in every experience band:
  their comparisons are exploratory.
- Results describe survey volunteers, not all tech workers in France; differences are associations, not causes.
"""
    )
