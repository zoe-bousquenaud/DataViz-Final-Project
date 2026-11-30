"""Axis 1 — Where you work: remote, hybrid or on-site. Owner: Julian. Branch: axe-julian

Display only: every calculation is in logic_axis1.py (no Streamlit there).
The 2026 survey has no French region or city, so the original geography question was reframed
around the work setting (`WorkSetting`): where respondents work, rather than in which city.
Same layout as the main dashboard (app.py): filters in the sidebar with a reset button,
three tabs (The finding / Explore / Data), three Matplotlib figures in the shared palette,
and the population under every figure.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

import logic
import logic_axis1
from shared import get_respondents, population_caption, too_few

st.set_page_config(page_title="Axis 1 · Work setting", layout="wide")

# Palette and helpers of the main dashboard (app.py)
GREY, LIGHT, ACCENT, INK, MUTED = "#BDBDBD", "#E5E5E5", "#C2410C", "#1A2331", "#666666"
BANDS = logic.EXPERIENCE_BANDS
SETTING_COLOURS = {
    False: [GREY, INK, ACCENT],                          # On-site, Hybrid or flexible, Fully remote
    True: [GREY, "#8A8A8A", INK, "#E8A27C", ACCENT],     # the five survey answers
}


def euros(value):
    """€54,000 -> '€54k'; None -> '—' (indicator that cannot be computed)."""
    if value is None or pd.isna(value):
        return "—"
    text = f"€{abs(value) / 1000:,.1f}k".replace(".0k", "k")
    return f"-{text}" if value < 0 else text


def signed(value):
    """Signed amount, e.g. '+€10.7k' or '-€3k'."""
    return "—" if value is None or pd.isna(value) else ("+" if value >= 0 else "") + euros(value)


def clean(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0, colors=MUTED)


def reset_filters():
    """Callback of the reset button: it runs before the next rerun draws the widgets."""
    st.session_state.axis1_filters_version += 1


if "axis1_filters_version" not in st.session_state:
    st.session_state.axis1_filters_version = 0
version = st.session_state.axis1_filters_version

people = get_respondents()

st.title("Where you work: remote, hybrid or on-site")
st.caption(
    "Respondents living in France, employed, paid in euros, annual total compensation between €15,000 and "
    f"€300,000 (n = {len(people):,}) · 2026 · source: Stack Overflow Developer Survey 2026"
)

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.subheader("Filters")
    first_band, last_band = st.select_slider(
        "Years of professional experience",
        options=BANDS,
        value=(BANDS[0], BANDS[-1]),
        help="Years of professional work experience (WorkExp), grouped in five bands.",
        key=f"axis1_experience_{version}",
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
        key=f"axis1_levels_{version}",
    )
    detailed = st.toggle(
        "Detailed work settings (5)",
        value=False,
        help="Split 'Hybrid or flexible' into its three survey answers. Groups become smaller.",
        key=f"axis1_detailed_{version}",
    )
    order = logic_axis1.setting_order(detailed)

    bands = BANDS[BANDS.index(first_band): BANDS.index(last_band) + 1]
    if bands == BANDS:
        bands = []
    selection = logic.filter_respondents(logic_axis1.add_work_setting(people, detailed), bands, levels)
    counts = selection["work_setting"].value_counts()

    group = st.selectbox("Compare this setting…", options=order, index=len(order) - 1,
                         key=f"axis1_group_{version}_{detailed}")
    others = [s for s in order if s != group]
    default_reference = max(others, key=lambda s: counts.get(s, 0))
    reference = st.selectbox("…with this one", options=others, index=others.index(default_reference),
                             key=f"axis1_reference_{version}_{detailed}")
    st.button("Reset filters", on_click=reset_filters)

    st.divider()
    st.subheader("About")
    st.write(
        "At comparable experience, do respondents who work fully remotely, in a hybrid set-up or on site report "
        "different salaries? For the recruiter: a client who requires presence on site may need to offer more, or "
        "accept a smaller pool of candidates. The survey has no French region or city, so this axis looks at "
        "where people work instead. Figures describe survey volunteers, not all developers in France."
    )

too_few(len(selection))

filters_text = (f"experience: {', '.join(bands) if bands else 'all bands'} · "
                f"responsibility: {', '.join(levels) if levels else 'all levels'}")
palette = dict(zip(order, SETTING_COLOURS[detailed]))
kpis = logic_axis1.compute_axis_kpis(selection, group, reference)
band_gaps, overall = logic_axis1.gap_at_equal_experience(selection, group, reference)
grid = logic_axis1.salary_by_setting_and_band(selection, detailed)

finding, explore, data = st.tabs(["The finding", "Explore", "Data"])

# ------------------------------------------------------------------ tab 1: the finding
with finding:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Respondents", f"{kpis['respondents']:,}", help="With a known work setting, after the filters.")
    c2.metric(f"Share {group.lower()}", "—" if kpis["share_group"] is None else f"{kpis['share_group']:.0%}")
    c3.metric(f"Raw gap, {group.lower()} vs {reference.lower()}", signed(kpis["raw_gap"]),
              help=f"Median of {group} minus median of {reference}, all experience levels mixed: "
                   f"{euros(kpis['median_group'])} vs {euros(kpis['median_reference'])}. '—' when a setting has "
                   f"fewer than {logic.MIN_N_SHOWN} respondents.")
    c4.metric("Gap at equal experience", signed(overall["gap_eur"]),
              help="Average of the gaps measured inside each experience band where both settings have at least "
                   f"{logic.MIN_N_SHOWN} respondents, weighted by band size.")
    if overall["gap_eur"] is not None:
        st.caption(f"Gap at equal experience: 95% bootstrap interval {signed(overall['ci_low'])} to "
                   f"{signed(overall['ci_high'])}, from {overall['respondents']} respondents in the bands "
                   f"{', '.join(overall['bands_used'])}.")
    else:
        st.caption(f"{group} and {reference} cannot be compared at equal experience: no band has at least "
                   f"{logic.MIN_N_SHOWN} respondents in both settings.")

    # Figure 1: median by experience band and work setting
    shown = grid.dropna(subset=["median"])
    if shown.empty:
        st.info(f"No experience band × work setting has at least {logic.MIN_N_SHOWN} respondents in this selection.")
    else:
        if overall["gap_eur"] is not None:
            title = (f"At equal experience, {group.lower()} respondents report {signed(overall['gap_eur'])} vs "
                     f"{reference.lower()}, against {signed(kpis['raw_gap'])} with experience mixed")
        else:
            title = "Median salary by experience band and work setting"
        present = [b for b in BANDS if b in set(shown["experience_band"].astype(str))]
        y_of = {band: i for i, band in enumerate(reversed(present))}
        fig, ax = plt.subplots(figsize=(10, 0.7 * len(present) + 1.6), layout="constrained")
        for band in present:
            in_band = shown.loc[shown["experience_band"].astype(str).eq(band)]
            ax.hlines(y_of[band], in_band["median"].min() / 1000, in_band["median"].max() / 1000,
                      color=LIGHT, linewidth=3, zorder=1)
        for setting in order:
            points = shown.loc[shown["work_setting"].astype(str).eq(setting)]
            if points.empty:
                continue
            ys = [y_of[str(b)] for b in points["experience_band"]]
            ax.scatter(points["median"] / 1000, ys, s=110, zorder=3, linewidths=2,
                       facecolors=["white" if small else palette[setting] for small in points["small_group"]],
                       edgecolors=palette[setting] if palette[setting] != GREY else "#8A8A8A")
            for xv, yv, n in zip(points["median"] / 1000, ys, points["respondents"]):
                ax.text(xv, yv + 0.22, f"n={n}", ha="center", fontsize=7.5, color=MUTED)
        ax.set_yticks(list(y_of.values()), [f"{b} years" for b in y_of], fontsize=10)
        ax.set_ylim(-0.6, len(present) - 0.3)
        ax.xaxis.set_major_formatter(lambda value, _: f"€{value:.0f}k")
        ax.grid(axis="x", color="#EEEEEE")
        ax.set_axisbelow(True)
        clean(ax)
        for i, setting in enumerate(order):
            ax.text(i * (1 / len(order)), 1.02, f"● {setting}", transform=ax.transAxes, fontsize=9,
                    color=palette[setting] if palette[setting] != GREY else "#8A8A8A", fontweight="bold")
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=24)
        st.pyplot(fig)
        plt.close(fig)
        population_caption(int(grid["respondents"].sum()),
                           f"{filters_text} · dots: median per experience band and work setting; hollow dots: fewer "
                           f"than {logic.MIN_N_RELIABLE} respondents · groups under {logic.MIN_N_SHOWN} not drawn")

# ------------------------------------------------------------------ tab 2: explore
with explore:
    st.subheader(f"The gap, band by band: {group.lower()} minus {reference.lower()}")
    usable = band_gaps.loc[band_gaps["used"]] if not band_gaps.empty else band_gaps
    group_n, reference_n = f"{group} n", f"{reference} n"
    if usable.empty:
        st.info(f"No experience band has at least {logic.MIN_N_SHOWN} respondents in both settings. "
                "Widen the filters or switch off the detailed settings.")
    else:
        y = np.arange(len(usable))[::-1]
        fig, ax = plt.subplots(figsize=(10, 0.7 * len(usable) + 1.3), layout="constrained")
        ax.hlines(y, usable["ci_low"] / 1000, usable["ci_high"] / 1000, color=GREY, linewidth=3)
        ax.plot(usable["gap_eur"] / 1000, y, "o", color=ACCENT, markersize=9, zorder=3)
        ax.axvline(0, color=INK, linewidth=1, linestyle="--")
        for yi, (_, row) in zip(y, usable.iterrows()):
            ax.text(row["gap_eur"] / 1000, yi + 0.22,
                    f"{signed(row['gap_eur'])}  ({row[group_n]} vs {row[reference_n]})",
                    ha="center", fontsize=8.5, color=INK)
        ax.set_yticks(y, [f"{b} years" for b in usable["experience_band"]], fontsize=10)
        ax.set_ylim(-0.6, len(usable) - 0.3)
        ax.xaxis.set_major_formatter(lambda value, _: ("+" if value > 0 else "-" if value < 0 else "")
                                     + f"€{abs(value):.0f}k")
        ax.grid(axis="x", color="#EEEEEE")
        ax.set_axisbelow(True)
        clean(ax)
        st.pyplot(fig)
        plt.close(fig)
        skipped = band_gaps.loc[~band_gaps["used"], "experience_band"].tolist()
        population_caption(int(usable[[group_n, reference_n]].to_numpy().sum()),
                           f"{filters_text} · dots: difference of medians in the band; lines: 95% bootstrap interval; "
                           f"labels: respondents in {group} vs {reference}"
                           + (f" · bands not shown (fewer than {logic.MIN_N_SHOWN} in a setting): {', '.join(skipped)}"
                              if skipped else ""))
        st.caption("An interval that crosses the dashed line means this band alone cannot tell the two settings apart.")

    st.subheader("Who works where: the work setting changes across a career")
    mix = logic_axis1.setting_mix(selection, detailed)
    if mix.empty:
        st.info("No respondent with a known experience in this selection.")
    else:
        shares = mix.pivot(index="experience_band", columns="work_setting", values="share")
        shares = shares.reindex(index=[b for b in BANDS if b in set(mix["experience_band"].astype(str))],
                                columns=order).fillna(0)
        totals = mix.groupby("experience_band", observed=True)["band_total"].first()
        y = np.arange(len(shares))[::-1]
        fig, ax = plt.subplots(figsize=(10, 0.65 * len(shares) + 1.4), layout="constrained")
        left = np.zeros(len(shares))
        for setting in order:
            values = shares[setting].to_numpy()
            ax.barh(y, values, 0.6, left=left, color=palette[setting], label=setting)
            for yi, l, v in zip(y, left, values):
                if v >= 0.08:
                    ax.text(l + v / 2, yi, f"{v:.0%}", ha="center", va="center", fontsize=8.5,
                            color=INK if palette[setting] in (GREY, LIGHT, "#E8A27C") else "white")
            left += values
        ax.set_yticks(y, [f"{b} years (n = {totals.get(b, 0)})" for b in shares.index], fontsize=10)
        ax.set_xlim(0, 1)
        ax.xaxis.set_major_formatter(lambda value, _: f"{value:.0%}")
        ax.legend(ncols=len(order), loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=9)
        clean(ax)
        st.pyplot(fig)
        plt.close(fig)
        population_caption(len(selection), f"{filters_text} · bars: share of each work setting within each experience band")
        st.caption("If one setting is concentrated in the senior bands, its raw median is pulled up by experience: "
                   "this is why The finding compares settings band by band.")

# ------------------------------------------------------------------ tab 3: data
with data:
    euro = {c: st.column_config.NumberColumn(f"{c.upper() if c.startswith('q') else c.capitalize()} (€)", format="%.0f")
            for c in ["median", "q1", "q3"]}
    st.markdown("**Salary by work setting, all selected experience levels**")
    st.dataframe(logic_axis1.salary_by_setting(selection, detailed), hide_index=True, column_config={
        "work_setting": "Work setting", "respondents": "Respondents", **euro,
        "small_group": st.column_config.CheckboxColumn(f"Under {logic.MIN_N_RELIABLE}")})

    st.markdown("**Median by experience band and work setting**")
    st.dataframe(grid, hide_index=True, column_config={
        "experience_band": "Experience (years)", "work_setting": "Work setting", "respondents": "Respondents",
        "median": euro["median"], "small_group": st.column_config.CheckboxColumn(f"Under {logic.MIN_N_RELIABLE}")})

    st.markdown(f"**Gap {group} − {reference}, band by band**")
    st.dataframe(band_gaps, hide_index=True, column_config={
        "experience_band": "Experience (years)",
        "gap_eur": st.column_config.NumberColumn("Gap (€)", format="%+.0f"),
        "ci_low": st.column_config.NumberColumn("Interval low (€)", format="%+.0f"),
        "ci_high": st.column_config.NumberColumn("Interval high (€)", format="%+.0f"),
        "used": st.column_config.CheckboxColumn("Enough respondents")})

    st.markdown(
        f"""
**Method and limits**

- Work setting is the survey answer `WorkSetting`, grouped into on-site, hybrid or flexible, and fully remote
  (or its five original answers with the detailed toggle).
- Salaries are compared with the median; statistics are hidden below {logic.MIN_N_SHOWN} respondents and
  flagged below {logic.MIN_N_RELIABLE}.
- The gap at equal experience compares settings inside each experience band, then averages the band gaps
  weighted by band size; 95% intervals come from a bootstrap (2,000 resamples, fixed seed).
- Some groups are small (fully remote juniors, on-site respondents with 11–20 years): read their n.
- A gap is an association, not an effect of remote work: fully remote respondents may work more often for
  foreign or larger employers, or in better-paid roles, which this axis does not separate (job families and
  employers are studied in axes 2 and 3).
- Results describe survey volunteers, not all developers in France.
"""
    )