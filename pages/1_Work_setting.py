"""Axis 1 — Where you work: remote, hybrid or on-site. Owner: Julian. Branch: axe-julian

Display only: every calculation is in logic_axis1.py (no Streamlit there).
The 2026 survey has no French region or city, so the original geography question was reframed
around the work setting (`WorkSetting`): where respondents work, rather than in which city.
"""
import altair as alt
import pandas as pd
import streamlit as st

import logic
import logic_axis1
from shared import get_respondents, population_caption, too_few

st.set_page_config(page_title="Axis 1 · Work setting", layout="wide")

GREY, ACCENT, INK = "#9E9E9E", "#C2410C", "#1A2331"
PALETTES = {
    False: ["#9E9E9E", "#1A2331", "#C2410C"],
    True: ["#9E9E9E", "#5F6B7A", "#1A2331", "#E8A27C", "#C2410C"],
}


def euros(value):
    """'€54k' style label, or an en dash when the value cannot be computed."""
    return "–" if value is None or pd.isna(value) else f"€{value / 1000:,.1f}k".replace(".0k", "k")


def signed_euros(value):
    return "–" if value is None or pd.isna(value) else f"{'+' if value >= 0 else '−'}€{abs(value) / 1000:,.1f}k"


st.title("Where you work: remote, hybrid or on-site")
st.markdown(
    "**Question of the axis:** at comparable experience, do respondents who work fully remotely, in a "
    "hybrid set-up or on site report different salaries, and how does the work setting change across a career?  \n"
    "**Why it matters to the sponsor:** a client who requires presence on site may need to offer more, or "
    "accept a smaller pool of candidates, than one who allows remote work."
)
st.info(
    "This axis replaces the original geography question: the 2026 survey records the country only, with no "
    "French region or city. The work setting tells *where* respondents work instead.",
    icon="ℹ️",
)

# ------------------------------------------------------------------ filters
people = get_respondents()

with st.container(border=True):
    col_exp, col_resp, col_detail = st.columns([2, 2, 1])
    bands = col_exp.multiselect("Experience bands (years)", logic.EXPERIENCE_BANDS,
                                help="Empty = every band.")
    levels = col_resp.multiselect("Responsibility level", logic.RESPONSIBILITY_LEVELS,
                                  help="Empty = every level.")
    detailed = col_detail.toggle("Detailed settings (5)", value=False,
                                 help="Split 'Hybrid or flexible' into its three survey answers. "
                                      "Groups become smaller.")

    order = logic_axis1.setting_order(detailed)
    selection = logic.filter_respondents(logic_axis1.add_work_setting(people, detailed), bands, levels)
    counts = selection["work_setting"].value_counts()

    col_group, col_ref = st.columns(2)
    group = col_group.selectbox("Compare this setting…", order, index=len(order) - 1)
    others = [s for s in order if s != group]
    default_ref = max(others, key=lambda s: counts.get(s, 0))
    reference = col_ref.selectbox("…with this one", others, index=others.index(default_ref))

too_few(len(selection))
palette = alt.Scale(domain=order, range=PALETTES[detailed])
filters_text = (f"experience: {', '.join(bands) if bands else 'all bands'} · "
                f"responsibility: {', '.join(levels) if levels else 'all levels'}")

# ------------------------------------------------------------------ headline indicators
kpis = logic_axis1.compute_axis_kpis(selection, group, reference)
band_gaps, overall = logic_axis1.gap_at_equal_experience(selection, group, reference)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Respondents", f"{kpis['respondents']:,}")
m2.metric(f"Share {group.lower()}", "–" if kpis["share_group"] is None else f"{kpis['share_group']:.0%}")
m3.metric(f"Raw gap, {group.lower()} vs {reference.lower()}", signed_euros(kpis["raw_gap"]),
          help=f"Median of {group} minus median of {reference}, all experience levels mixed: "
               f"{euros(kpis['median_group'])} vs {euros(kpis['median_reference'])}.")
m4.metric("Gap at equal experience", signed_euros(overall["gap_eur"]),
          help="Average of the gaps measured inside each experience band (bands with at least "
               f"{logic.MIN_N_SHOWN} respondents in both settings), weighted by band size.")
if overall["gap_eur"] is not None:
    st.caption(f"Gap at equal experience: 95% bootstrap interval {signed_euros(overall['ci_low'])} to "
               f"{signed_euros(overall['ci_high'])}, from {overall['respondents']} respondents in the bands "
               f"{', '.join(overall['bands_used'])}.")
else:
    st.caption("No experience band has enough respondents in both settings to compare them at equal experience.")

st.divider()

# ------------------------------------------------------------------ view 1: medians by band and setting
grid = logic_axis1.salary_by_setting_and_band(selection, detailed)
shown = grid.dropna(subset=["median"])

if overall["gap_eur"] is not None:
    title_1 = (f"At equal experience, {group.lower()} respondents report {signed_euros(overall['gap_eur'])} "
               f"vs {reference.lower()}, against {signed_euros(kpis['raw_gap'])} when experience is mixed")
else:
    title_1 = "Median salary by experience band and work setting"
st.subheader(title_1)

points = alt.Chart(shown).mark_circle(size=170, opacity=1).encode(
    x=alt.X("median:Q", title="Median annual total compensation (EUR)",
            axis=alt.Axis(format="~s", labelExpr="'€' + format(datum.value / 1000, ',.0f') + 'k'"),
            scale=alt.Scale(zero=False)),
    y=alt.Y("experience_band:N", sort=logic.EXPERIENCE_BANDS, title="Experience (years)"),
    color=alt.Color("work_setting:N", scale=palette, title="Work setting",
                    legend=alt.Legend(orient="top")),
    tooltip=[alt.Tooltip("experience_band:N", title="Experience"),
             alt.Tooltip("work_setting:N", title="Setting"),
             alt.Tooltip("median:Q", title="Median (EUR)", format=",.0f"),
             alt.Tooltip("respondents:Q", title="Respondents"),
             alt.Tooltip("small_group:N", title="Fewer than 20")],
)
rules = alt.Chart(shown).mark_rule(color="#DDDDDD", strokeWidth=2).encode(
    x="min(median):Q", x2="max(median):Q",
    y=alt.Y("experience_band:N", sort=logic.EXPERIENCE_BANDS),
)
st.altair_chart((rules + points).properties(height=300), width="stretch")
population_caption(int(grid["respondents"].sum()),
                   f"{filters_text} · dots: median per experience band and work setting · "
                   f"groups under {logic.MIN_N_SHOWN} respondents not drawn (hover a dot for its n)")

# ------------------------------------------------------------------ view 2: the gap, band by band
st.subheader(f"The gap, band by band: {group.lower()} minus {reference.lower()}")
usable = band_gaps.loc[band_gaps["used"]] if not band_gaps.empty else band_gaps
if usable.empty:
    st.warning(f"No experience band has at least {logic.MIN_N_SHOWN} respondents in both settings. "
               "Widen the filters or switch off the detailed settings.")
else:
    usable = usable.assign(n_label=usable[f"{group} n"].astype(str) + " vs " + usable[f"{reference} n"].astype(str))
    base = alt.Chart(usable).encode(y=alt.Y("experience_band:N", sort=logic.EXPERIENCE_BANDS, title="Experience (years)"))
    bars = base.mark_rule(strokeWidth=3, color=GREY).encode(
        x=alt.X("ci_low:Q", title="Median gap (EUR), with 95% bootstrap interval",
                axis=alt.Axis(labelExpr="(datum.value >= 0 ? '+€' : '−€') + format(abs(datum.value) / 1000, ',.0f') + 'k'")),
        x2="ci_high:Q")
    dots = base.mark_circle(size=170, color=ACCENT, opacity=1).encode(
        x="gap_eur:Q",
        tooltip=[alt.Tooltip("experience_band:N", title="Experience"),
                 alt.Tooltip("gap_eur:Q", title="Gap (EUR)", format="+,.0f"),
                 alt.Tooltip("ci_low:Q", title="Interval low", format="+,.0f"),
                 alt.Tooltip("ci_high:Q", title="Interval high", format="+,.0f"),
                 alt.Tooltip("n_label:N", title="Respondents")])
    labels = base.mark_text(align="left", dx=8, dy=-12, fontSize=11, color=INK).encode(
        x="gap_eur:Q", text=alt.Text("n_label:N"))
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK, strokeDash=[4, 4]).encode(x="x:Q")
    st.altair_chart((bars + dots + labels + zero).properties(height=230), width="stretch")
    skipped = band_gaps.loc[~band_gaps["used"], "experience_band"].tolist() if not band_gaps.empty else []
    population_caption(int(usable[[f"{group} n", f"{reference} n"]].to_numpy().sum()),
                       f"{filters_text} · labels: respondents in {group} vs {reference} · "
                       + (f"bands not shown (fewer than {logic.MIN_N_SHOWN} in a setting): {', '.join(skipped)}"
                          if skipped else "every band shown"))
    st.caption("An interval that crosses the dashed line means this band alone cannot tell the two settings apart.")

# ------------------------------------------------------------------ view 3: who works where
st.subheader("Who works where: the work setting changes across a career")
mix = logic_axis1.setting_mix(selection, detailed)
stack = alt.Chart(mix).mark_bar().encode(
    x=alt.X("share:Q", stack="normalize", title="Share of the band", axis=alt.Axis(format="%")),
    y=alt.Y("experience_band:N", sort=logic.EXPERIENCE_BANDS, title="Experience (years)"),
    color=alt.Color("work_setting:N", scale=palette, title="Work setting", legend=alt.Legend(orient="top"),
                    sort=order),
    order=alt.Order("setting_rank:Q"),
    tooltip=[alt.Tooltip("experience_band:N", title="Experience"),
             alt.Tooltip("work_setting:N", title="Setting"),
             alt.Tooltip("share:Q", title="Share", format=".0%"),
             alt.Tooltip("respondents:Q", title="Respondents"),
             alt.Tooltip("band_total:Q", title="Band total")],
).transform_calculate(setting_rank=f"indexof({order}, datum.work_setting)")
st.altair_chart(stack.properties(height=260), width="stretch")
population_caption(len(selection), f"{filters_text} · bars: share of each work setting within each experience band")
st.caption("If one setting is concentrated in the senior bands, its raw median is pulled up by experience: "
           "this is why the comparison above is made band by band.")

# ------------------------------------------------------------------ table and limits
with st.expander("Numbers behind the views"):
    st.markdown("**Salary by work setting, all selected experience levels**")
    st.dataframe(logic_axis1.salary_by_setting(selection, detailed), hide_index=True,
                 column_config={c: st.column_config.NumberColumn(format="€%,.0f") for c in ["median", "q1", "q3"]})
    st.markdown("**Median by experience band and work setting**")
    st.dataframe(grid, hide_index=True,
                 column_config={"median": st.column_config.NumberColumn(format="€%,.0f")})
    st.markdown(f"**Gap {group} − {reference}, band by band**")
    st.dataframe(band_gaps, hide_index=True,
                 column_config={c: st.column_config.NumberColumn(format="€%+,.0f") for c in ["gap_eur", "ci_low", "ci_high"]})
    population_caption(len(selection), filters_text)

st.markdown(
    "**What this page cannot say.** These are self-reported answers from volunteers, not all developers in "
    "France. Some groups are small (fully remote juniors, on-site respondents with 11–20 years): read their n. "
    "A gap is an association, not an effect of remote work: fully remote respondents may work more often for "
    "foreign or larger employers, or in better-paid roles, which the survey does not let us separate here "
    "(job families and employers are studied in axes 2 and 3)."
)