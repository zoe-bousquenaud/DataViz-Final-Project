"""Axis 5 — International. Owner: Zoé. Branch: axe_zoe.

At the same experience and profile, how do salaries differ between France, its neighbours,
the Netherlands and the United States?

Display only: the population and every number come from logic_axis5.py (no Streamlit there).
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

import logic
import logic_axis5 as axis
from shared import get_survey, too_few

st.set_page_config(page_title="Axis 5 · International", layout="wide")

GREY, LIGHT, ACCENT, INK, MUTED = "#BDBDBD", "#E5E5E5", "#C2410C", "#1A2331", "#666666"
BANDS = logic.EXPERIENCE_BANDS


@st.cache_data
def get_population():
    """Population of axis 5 (9 countries, local currency, €15k–€300k), built once from the cached survey."""
    return axis.build_population(get_survey())


def euros(value, sign=False):
    """54000 -> '€54k'; with sign: '+€18.5k' / '−€1.9k'; NaN -> '—'."""
    if value is None or pd.isna(value):
        return "—"
    prefix = ("+" if value > 0 else "−" if value < 0 else "") if sign else ("−" if value < 0 else "")
    return f"{prefix}€{abs(value) / 1000:,.1f}k".replace(".0k", "k")


def clean(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)


if "axis5_filters_version" not in st.session_state:
    st.session_state.axis5_filters_version = 0


def reset_filters():
    """Callback of the reset button: new widget keys bring every filter back to its default."""
    st.session_state.axis5_filters_version += 1


population = get_population()
version = st.session_state.axis5_filters_version

# ----------------------------------------------------------------------------- filters
with st.sidebar:
    st.subheader("Filters")
    countries = st.multiselect(
        "Countries compared with France",
        options=axis.COMPARED_COUNTRIES,
        default=axis.COMPARED_COUNTRIES,
        help="France's neighbours, the Netherlands and the United States. France is always shown as the reference.",
        key=f"axis5_countries_{version}",
    )
    first_band, last_band = st.select_slider(
        "Years of professional experience",
        options=BANDS,
        value=(BANDS[0], BANDS[-1]),
        help="Years of professional work experience (WorkExp), grouped in five bands.",
        key=f"axis5_experience_{version}",
    )
    roles = st.multiselect(
        "Role",
        options=axis.main_roles(population),
        default=[],
        placeholder="All roles",
        help="Roles with at least 20 respondents in France.",
        key=f"axis5_roles_{version}",
    )
    levels = st.multiselect(
        "Level of responsibility",
        options=logic.RESPONSIBILITY_LEVELS,
        default=[],
        placeholder="All levels",
        key=f"axis5_levels_{version}",
    )
    st.button("Reset filters", on_click=reset_filters, key="axis5_reset")

    st.divider()
    st.subheader("About this axis")
    st.write(
        "At the same experience, how much more or less do respondents abroad report than respondents in France? "
        "The gap is computed within each experience band, then averaged with France's experience mix, "
        "so that a country with more seniors does not look better paid for that reason alone."
    )

st.title("At equal experience, France trails its northern neighbours, and the US is far ahead")

if not countries:
    st.warning("Choose at least one country to compare with France, or click Reset filters.")
    st.stop()

bands = BANDS[BANDS.index(first_band): BANDS.index(last_band) + 1]
selection = axis.filter_population(population, countries, [] if bands == BANDS else bands, roles, levels)
counts = axis.respondents_by_country(selection)

st.caption(axis.population_text(selection))
too_few(int(counts[axis.REFERENCE]))

gaps = axis.adjusted_gaps(selection)
summary = axis.gap_summary(gaps)
medians = axis.country_medians(selection)
france_median = medians.set_index("country").loc[axis.REFERENCE, "median"]

# ----------------------------------------------------------------------------- indicators
c1, c2, c3, c4 = st.columns(4)
c1.metric("Median in France", euros(france_median), help=f"{int(counts[axis.REFERENCE]):,} respondents in France.")
c2.metric("Countries paying more at equal experience", f"{summary['above']} of {summary['compared']}",
          help="Countries whose 95% interval of the gap with France is entirely above zero.")
largest = summary["largest"]
c3.metric(f"Largest gap at equal experience{': ' + largest['country'] if largest else ''}",
          euros(largest["gap"], sign=True) if largest else "—")
c4.metric("Level with France", ", ".join(summary["level"]) if summary["level"] else "None",
          help="Countries whose 95% interval of the gap with France includes zero.")

fair, career, raw, data = st.tabs(["At equal experience", "Across the career", "Raw medians", "Data"])

# ----------------------------------------------------------------------------- tab 1: the fair comparison
with fair:
    shown = gaps.dropna(subset=["gap"])
    if shown.empty:
        st.info("No country has an experience band with at least 10 respondents on both sides: widen the filters.")
    else:
        title = (f"How much more or less than France, at equal experience: "
                 f"{summary['above']} of {summary['compared']} countries report more")
        if summary["level"]:
            title += f"; level: {', '.join(summary['level'])}"
        fig, ax = plt.subplots(figsize=(10, 0.55 * len(shown) + 1.6), layout="constrained")
        y = np.arange(len(shown))
        ax.axvline(0, color=ACCENT, linewidth=1.5)
        for yi, row in zip(y, shown.itertuples()):
            colour = MUTED if row.respondents < 100 else INK
            ax.hlines(yi, row.ci_low / 1000, row.ci_high / 1000, color=GREY, linewidth=5)
            ax.plot(row.raw_gap / 1000, yi, "o", mfc="white", mec=MUTED, markersize=7)
            ax.plot(row.gap / 1000, yi, "o", color=colour, markersize=8, zorder=3)
            ax.text(max(row.ci_high, row.raw_gap) / 1000 + 2, yi, f"{euros(row.gap, sign=True)}  (n = {row.respondents:,})",
                    va="center", fontsize=9, color=colour)
        ax.set_yticks(y, [c + (" (small sample)" if n < 100 else "") for c, n in zip(shown["country"], shown["respondents"])])
        ax.xaxis.set_major_formatter(lambda v, _: f"{'+' if v > 0 else '−'}€{abs(v):.0f}k" if v else "0")
        ax.set_xlabel("Difference with France in median annual salary, at equal experience (€ per year)",
                      color=MUTED, fontsize=9)
        ax.set_ylim(-0.6, len(shown) - 0.1)
        ax.text(0.5, len(shown) - 0.45, f"France = 0 (reference; France's median: {euros(france_median)})",
                color=ACCENT, fontsize=9, fontweight="bold", ha="left", va="center")
        right = np.nanmax(shown[["ci_high", "raw_gap"]].to_numpy()) / 1000
        left = np.nanmin(shown[["ci_low", "raw_gap"]].to_numpy()) / 1000
        ax.set_xlim(min(left, 0) - 8, max(right, 0) + 25)
        ax.grid(axis="x", color="#EEEEEE"); clean(ax)
        ax.tick_params(axis="x", labelsize=8, colors=MUTED)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK)
        st.pyplot(fig)
        st.caption(
            "Each dot is a difference with France, not a salary: 0 is France. "
            "● gap with France at equal experience (median within each experience band, averaged with France's "
            "experience mix), grey bar: 95% bootstrap interval · ○ raw gap, all experience levels mixed · "
            + axis.population_text(selection)
        )
    hidden = gaps.loc[gaps["gap"].isna(), "country"].tolist()
    if hidden:
        st.caption(f"Not enough respondents to compare at equal experience: {', '.join(hidden)}.")

# ----------------------------------------------------------------------------- tab 2: across the career
with career:
    comparable = gaps.dropna(subset=["gap"])["country"].tolist()
    if not comparable:
        st.info("No country can be compared with these filters.")
    else:
        default = comparable.index("Germany") if "Germany" in comparable else len(comparable) - 1
        country = st.selectbox("Country compared with France", comparable, index=default, key=f"axis5_career_{version}")
        by_band = axis.band_gaps(selection, country)
        valid = by_band.dropna(subset=["gap"])

        fig, ax = plt.subplots(figsize=(10, 4.4), layout="constrained")
        x = np.array([BANDS.index(b) for b in valid["experience_band"]])
        for column, colour, name, n_column in [("country_median", INK, country, "country_n"),
                                               ("france_median", ACCENT, axis.REFERENCE, "france_n")]:
            values = valid[column].to_numpy() / 1000
            ax.plot(x, values, marker="o", linewidth=3 if name == axis.REFERENCE else 2.2, markersize=7, color=colour)
            for xi, v, n in zip(x, values, valid[n_column]):
                if n < logic.MIN_N_RELIABLE:
                    ax.plot(xi, v, "o", mfc="white", mec=colour, markersize=7, zorder=3)
                ax.annotate(euros(v * 1000), (xi, v), xytext=(0, 9 if name != axis.REFERENCE else -15),
                            textcoords="offset points", ha="center", fontsize=8.5, color=colour)
            ax.text(x[-1] + 0.15, values[-1], name, color=colour, fontsize=10, fontweight="bold", va="center")
        ax.set_xticks(range(len(BANDS)), [f"{b} years" for b in BANDS])
        ax.set_xlim(-0.3, len(BANDS) + 0.4)
        ax.margins(y=0.15)
        ax.yaxis.set_major_formatter(lambda v, _: f"€{v:.0f}k"); clean(ax)
        ax.tick_params(axis="y", labelsize=8, colors=MUTED); ax.grid(axis="y", color="#EEEEEE")
        widest = axis.widest_band(by_band)
        ax.set_title(f"{country} vs France: the gap is widest at {widest['experience_band']} years "
                     f"({euros(widest['gap'], sign=True)})", loc="left", fontsize=12, fontweight="bold", color=INK)
        st.pyplot(fig)
        st.caption(
            f"Lines: median annual total compensation per experience band · bands with fewer than {logic.MIN_N_SHOWN} "
            f"respondents on either side not drawn, hollow marker under {logic.MIN_N_RELIABLE} · "
            + axis.population_text(selection)
        )
        st.dataframe(
            by_band,
            hide_index=True,
            column_config={
                "experience_band": "Experience (years)",
                "france_n": "France n",
                "country_n": f"{country} n",
                "france_median": st.column_config.NumberColumn("France median (€)", format="%.0f"),
                "country_median": st.column_config.NumberColumn(f"{country} median (€)", format="%.0f"),
                "gap": st.column_config.NumberColumn("Gap (€)", format="%+.0f"),
                "relative_gap": st.column_config.NumberColumn("Gap (%)", format="percent"),
                "ci_low": st.column_config.NumberColumn("95% interval low (€)", format="%+.0f"),
                "ci_high": st.column_config.NumberColumn("95% interval high (€)", format="%+.0f"),
            },
        )

# ----------------------------------------------------------------------------- tab 3: raw medians
with raw:
    st.info("Raw medians mix all experience levels: a country with more seniors looks better paid for that reason "
            "alone. Use the first tab for the fair comparison.")
    shown = medians.dropna(subset=["median"])
    fig, ax = plt.subplots(figsize=(10, 0.5 * len(shown) + 1.4), layout="constrained")
    y = np.arange(len(shown))
    ax.barh(y, shown["median"] / 1000, 0.62,
            color=[ACCENT if c == axis.REFERENCE else (LIGHT if small else GREY)
                   for c, small in zip(shown["country"], shown["small_group"])])
    for yi, row in zip(y, shown.itertuples()):
        ax.text(row.median / 1000 + 1.5, yi, f"{euros(row.median)}  (n = {row.respondents:,})", va="center",
                fontsize=9, color=INK, fontweight="bold" if row.country == axis.REFERENCE else "normal")
    ax.set_yticks(y, shown["country"]); ax.set_xticks([]); clean(ax)
    ax.set_xlim(0, shown["median"].max() / 1000 * 1.3)
    below = axis.countries_below_france(medians)
    ax.set_title(f"Raw median salary by country: {len(below)} of {len(shown) - 1} countries below France",
                 loc="left", fontsize=12, fontweight="bold", color=INK)
    st.pyplot(fig)
    st.caption(f"Bars: median annual total compensation, all experience levels · light grey: fewer than "
               f"{logic.MIN_N_RELIABLE} respondents · " + axis.population_text(selection))

# ----------------------------------------------------------------------------- tab 4: data
with data:
    st.subheader("Gap with France at equal experience")
    st.dataframe(
        gaps,
        hide_index=True,
        column_config={
            "country": "Country",
            "respondents": "Respondents",
            "raw_gap": st.column_config.NumberColumn("Raw gap (€)", format="%+.0f"),
            "gap": st.column_config.NumberColumn("Gap at equal experience (€)", format="%+.0f"),
            "ci_low": st.column_config.NumberColumn("95% interval low (€)", format="%+.0f"),
            "ci_high": st.column_config.NumberColumn("95% interval high (€)", format="%+.0f"),
            "bands_used": "Experience bands compared",
            "verdict": "Reading",
        },
    )
    st.subheader("Median by country and experience band (€)")
    grid = axis.band_medians(selection)
    st.dataframe(grid.pivot(index="country", columns="experience_band", values="median")
                 .reindex(index=[c for c in axis.COUNTRIES if c in set(grid["country"])], columns=BANDS)
                 .style.format("{:,.0f}", na_rep="hidden"))
    st.caption(f"Respondents per cell (medians hidden below {logic.MIN_N_SHOWN}):")
    st.dataframe(grid.pivot(index="country", columns="experience_band", values="respondents")
                 .reindex(index=[c for c in axis.COUNTRIES if c in set(grid["country"])], columns=BANDS))
    st.caption(axis.population_text(selection))
