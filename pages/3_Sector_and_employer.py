"""Axis 3 — Sector and employer. Owner: Flavien. Branch: axe_flavien.

Influence of the industry and of the company size on salaries, at comparable experience.
Interface only: every computation lives in logic_axis3.py.
"""
import matplotlib.pyplot as plt
import streamlit as st

import logic
import logic_axis3 as ax3
from shared import get_respondents, population_caption, too_few

st.set_page_config(page_title="Axis 3 · Sector and employer", layout="wide")

GREY, LIGHT, ACCENT, INK, MUTED = "#BDBDBD", "#E5E5E5", "#C2410C", "#1A2331", "#666666"


@st.cache_data
def get_employers():
    """Shared population + sector family and company size group, computed once."""
    return ax3.add_employer_groups(get_respondents())


def euros(value):
    return "—" if value is None else f"€{value:,.0f}"


def reset_filters():
    st.session_state["axis3_version"] += 1


people = get_employers()
st.session_state.setdefault("axis3_version", 0)
version = st.session_state["axis3_version"]

# ---------- Sidebar: the reader's filters ----------
with st.sidebar:
    st.header("Filters")
    first, last = st.select_slider(
        "Years of professional experience",
        options=logic.EXPERIENCE_BANDS,
        value=(logic.EXPERIENCE_BANDS[0], logic.EXPERIENCE_BANDS[-1]),
        key=f"axis3_experience_{version}",
    )
    sectors = st.multiselect("Sector family", ax3.SECTOR_FAMILIES,
                             placeholder="All sectors", key=f"axis3_sectors_{version}")
    sizes = st.multiselect("Company size (employees)", ax3.SIZE_GROUPS,
                           placeholder="All sizes", key=f"axis3_sizes_{version}")
    st.button("Reset filters", on_click=reset_filters)

start, end = logic.EXPERIENCE_BANDS.index(first), logic.EXPERIENCE_BANDS.index(last)
full_range = (start, end) == (0, len(logic.EXPERIENCE_BANDS) - 1)
bands = [] if full_range else logic.EXPERIENCE_BANDS[start:end + 1]

selection = ax3.filter_employers(people, bands, sectors, sizes)
too_few(len(selection))
kpis = ax3.compute_axis3_kpis(selection)

gap = kpis["gap_at_equal_experience"]
if gap is not None and kpis["raw_gap"] is not None and gap <= -5000:
    st.title(f"IT services and consulting firms pay about €{abs(gap) / 1000:.0f}k less, "
             f"even at equal experience")
else:
    st.title("Sector and employer: median salary by industry and company size")
population_caption(len(selection))

finding, equal, size_tab, data_tab = st.tabs(
    ["The finding", "At equal experience", "Company size", "Data"])


with finding:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Respondents", f"{kpis['respondents']:,}", help="Sector known for "
              f"{kpis['with_sector']:,} of them")
    c2.metric("Median, IT services and consulting", euros(kpis["focus_median"]),
              help=f"n = {kpis['focus_n']}")
    c3.metric("Median, all other sectors", euros(kpis["others_median"]))
    c4.metric("Gap at equal experience", euros(gap),
              help="IT services minus other sectors, within each experience band, averaged "
                   f"over {kpis['bands_compared']} band(s) with at least {logic.MIN_N_SHOWN} "
                   "respondents on each side")

    table = ax3.salary_by_sector(selection)
    shown = table.dropna(subset=["median"]).iloc[::-1]  # highest median at the top
    if shown.empty:
        st.info("No sector family has enough respondents for these filters.")
    else:
        fig, axis = plt.subplots(figsize=(9, 0.55 * len(shown) + 1))
        colours = [ACCENT if s == ax3.FOCUS_SECTOR else GREY for s in shown["sector_family"]]
        bars = axis.barh(shown["sector_family"].astype(str), shown["median"], color=colours)
        labels = [f"€{m / 1000:.0f}k  ·  n = {n}" + (" *" if small else "")
                  for m, n, small in zip(shown["median"], shown["respondents"], shown["small_group"])]
        axis.bar_label(bars, labels=labels, padding=4, color=INK, fontsize=9)
        axis.set_xlim(0, table["median"].max() * 1.35)
        axis.set_title("Median annual salary by sector family", loc="left", color=INK)
        axis.spines[["top", "right", "bottom"]].set_visible(False)
        axis.set_xticks([])
        axis.tick_params(axis="y", colors=INK, length=0)
        st.pyplot(fig)
        plt.close(fig)
        hidden = table.loc[table["median"].isna(), "sector_family"].astype(str).tolist()
        note = f"* fewer than {logic.MIN_N_RELIABLE} respondents: read with caution"
        if hidden:
            note += f" · hidden (under {logic.MIN_N_SHOWN} respondents): {', '.join(hidden)}"
        population_caption(kpis["with_sector"], note)

with equal:
    st.subheader("IT services and consulting vs other sectors, band by band")
    gaps = ax3.focus_gap_by_experience(selection)
    computed = gaps.dropna(subset=["difference"])
    if computed.empty:
        st.info("The gap needs IT services and other sectors in the selection, with at least "
                f"{logic.MIN_N_SHOWN} respondents on each side within a band.")
    else:
        fig, axis = plt.subplots(figsize=(9, 0.6 * len(computed) + 1.2))
        positions = range(len(computed))[::-1]
        significant = computed["ci_high"] < 0
        for y, (_, row), strong in zip(positions, computed.iterrows(), significant):
            colour = ACCENT if strong else GREY
            axis.plot([row["ci_low"], row["ci_high"]], [y, y], color=colour, linewidth=3)
            axis.plot(row["difference"], y, "o", color=colour, markersize=9)
            axis.annotate(f"€{row['difference'] / 1000:+.1f}k  (n = {row['focus_n']} vs {row['others_n']})",
                          (row["ci_high"], y), xytext=(8, 0), textcoords="offset points",
                          va="center", fontsize=9, color=INK)
        axis.axvline(0, color=MUTED, linewidth=1)
        axis.set_yticks(list(positions), [f"{b} years" for b in computed["experience_band"]])
        axis.set_xlabel("Difference in median salary (€), with 95% bootstrap interval", color=MUTED)
        axis.set_title("Orange: the interval stays below zero", loc="left", color=INK, fontsize=10)
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(axis="y", length=0, colors=INK)
        st.pyplot(fig)
        plt.close(fig)
        skipped = gaps.loc[gaps["difference"].isna(), "experience_band"].tolist()
        note = f"bands not computed (under {logic.MIN_N_SHOWN} on one side): {', '.join(skipped)}" if skipped else ""
        population_caption(kpis["with_sector"], note)
        st.markdown(
            "If the gap came only from IT services hiring more juniors, it would vanish inside each "
            "band. Compare each dot with the zero line: orange marks the bands where the whole "
            "interval stays below zero. The intervals are wide, so read the size of the gap as an "
            "order of magnitude, not a precise figure.")

with size_tab:
    st.subheader("Median salary by company size")
    sizes_table = ax3.salary_by_size(selection)
    shown = sizes_table.dropna(subset=["median"])
    if shown.empty:
        st.info("No size group has enough respondents for these filters.")
    else:
        fig, axis = plt.subplots(figsize=(9, 3.6))
        colours = [ACCENT if g == "Under 20" else GREY for g in shown["size_group"]]
        bars = axis.bar(shown["size_group"].astype(str), shown["median"], color=colours)
        axis.bar_label(bars, labels=[f"€{m / 1000:.0f}k\nn = {n}" for m, n in
                                     zip(shown["median"], shown["respondents"])],
                       padding=3, color=INK, fontsize=9)
        axis.set_ylim(0, sizes_table["median"].max() * 1.3)
        axis.set_yticks([])
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(axis="x", length=0, colors=INK)
        axis.set_title("Only the smallest companies (under 20 employees) stand apart",
                       loc="left", color=INK, fontsize=10)
        st.pyplot(fig)
        plt.close(fig)
        population_caption(int(sizes_table["respondents"].sum()), "company size known")

with data_tab:
    money = st.column_config.NumberColumn(format="€%.0f")
    st.markdown("**By sector family**")
    st.dataframe(ax3.salary_by_sector(selection), hide_index=True,
                 column_config={"median": money, "q1": money, "q3": money})
    st.markdown("**IT services and consulting vs other sectors, by experience band**")
    st.dataframe(ax3.focus_gap_by_experience(selection), hide_index=True,
                 column_config={c: money for c in ["focus_median", "others_median",
                                                    "difference", "ci_low", "ci_high"]})
    st.markdown("**By company size**")
    st.dataframe(ax3.salary_by_size(selection), hide_index=True,
                 column_config={"median": money, "q1": money, "q3": money})
    population_caption(len(selection))