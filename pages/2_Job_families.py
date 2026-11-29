
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import streamlit as st

from logic_axis2 import (
    FAMILY_ORDER,
    family_coverage,
    filter_selection,
    prepare_axis2,
    role_mapping_table,
    salary_by_family,
    salary_by_job,
)

from shared import (
    get_respondents,
    population_caption,
    too_few,
)


# -------------------------------------------------------------------
# Page setup
# -------------------------------------------------------------------

st.set_page_config(
    page_title="Axis 2 · Job families",
    page_icon="💼",
    layout="wide",
)

population = prepare_axis2(get_respondents())

st.title("Best-paid tech job families in France")
st.caption(
    "Comparing salaries across job families and their specializations."
)

population_caption(len(population))


# -------------------------------------------------------------------
# Sidebar filter
# -------------------------------------------------------------------

st.sidebar.header("Filters")

selected_families = st.sidebar.multiselect(
    "Job families",
    options=FAMILY_ORDER,
    default=FAMILY_ORDER,
)

if selected_families:
    selection = filter_selection(
        population,
        families=selected_families,
    )
else:
    selection = population.iloc[0:0].copy()


if selection.empty:
    st.warning("No respondents match the selected filters.")
    st.stop()

if too_few(len(selection)):
    st.warning("The selected population is too small for a reliable comparison.")
    st.stop()


# -------------------------------------------------------------------
# Chart style
# -------------------------------------------------------------------

CHART_COLOR = "#4C78A8"
MEDIAN_COLOR = "#263B50"


def format_salary_axis(ax):
    """Format the salary axis in euros."""
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"€{value:,.0f}")
    )
    ax.set_xlabel("Annual salary (€)")
    ax.set_ylabel("")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def format_sample_label(row):
    """Add a star to groups with fewer than 20 respondents."""
    label = f"n={int(row['respondents'])}"

    if row["small_group"]:
        label += "*"

    return label


# -------------------------------------------------------------------
# Tabs
# -------------------------------------------------------------------

overview_tab, jobs_tab, data_tab = st.tabs([
    "Overview",
    "Job comparison",
    "Data",
])


# -------------------------------------------------------------------
# 1. Overview: compare job families
# -------------------------------------------------------------------

with overview_tab:
    st.subheader("Salary by job family")

    family_summary = salary_by_family(selection)

    chart_data = family_summary.dropna(
        subset=["median", "q1", "q3"]
    ).copy()

    if chart_data.empty:
        st.info("There is not enough data to compare the selected families.")
    else:
        chart_data = chart_data.sort_values(
            "median",
            ascending=True,
        )

        fig, ax = plt.subplots(figsize=(10, 4.5))

        positions = np.arange(len(chart_data))

        lower_error = chart_data["median"] - chart_data["q1"]
        upper_error = chart_data["q3"] - chart_data["median"]

        ax.barh(
            positions,
            chart_data["median"],
            height=0.55,
            color=CHART_COLOR,
        )

        ax.errorbar(
            chart_data["median"],
            positions,
            xerr=[
                lower_error,
                upper_error,
            ],
            fmt="none",
            ecolor=MEDIAN_COLOR,
            capsize=4,
        )

        ax.set_yticks(positions)
        ax.set_yticklabels(chart_data["job_family"])

        format_salary_axis(ax)
        ax.set_title("Median salary and interquartile range")

        for position, (_, row) in enumerate(chart_data.iterrows()):
            ax.text(
                row["median"],
                position,
                f"  {format_sample_label(row)}",
                va="center",
                fontsize=9,
            )

        ax.margins(x=0.15)

        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.caption(
        "Bars show median salaries; error bars show the 25th–75th percentile range."
    )

    st.caption(
        "Differences are descriptive and are not adjusted for differences "
        "in experience between job families."
    )

    st.caption(
        "* Groups with fewer than 20 respondents should be interpreted cautiously."
    )

    display_summary = family_summary.copy()

    display_summary["Interpretation"] = display_summary["small_group"].map({
        True: "Exploratory (n < 20)",
        False: "—",
    })

    display_summary = display_summary.drop(
        columns=["small_group"]
    ).rename(
        columns={
            "job_family": "Job family",
            "respondents": "Respondents",
            "median": "Median (€)",
            "q1": "Q1 (€)",
            "q3": "Q3 (€)",
        }
    )

    st.dataframe(
        display_summary,
        hide_index=True,
        use_container_width=True,
    )


# -------------------------------------------------------------------
# 2. Job comparison: compare salary distributions by role
# -------------------------------------------------------------------

with jobs_tab:
    st.subheader("Compare specializations")

    available_families = [
        family
        for family in FAMILY_ORDER
        if family in selection["job_family"].dropna().astype(str).unique()
    ]

    if not available_families:
        st.info("No job families are available with the current filters.")
    else:
        chosen_family = st.selectbox(
            "Select a job family",
            options=available_families,
        )

        job_summary = salary_by_job(
            selection,
            chosen_family,
        )

        chart_data = job_summary.dropna(
            subset=["median", "q1", "q3"]
        ).copy()

        if chart_data.empty:
            st.info(
                "There are not enough respondents to compare the roles in this family."
            )
        else:
            chart_data = chart_data.sort_values(
                "median",
                ascending=True,
            )

            roles = chart_data["Role"].tolist()

            family_selection = selection[
            selection["job_family"] == chosen_family
            ]

            boxplot_data = [
                family_selection.loc[
                    family_selection["Role"] == role,
                    "salary_eur",
                ].dropna().to_numpy()
                for role in roles
            ]

            labels = [
                f"{role} ({format_sample_label(row)})"
                for role, (_, row) in zip(
                    roles,
                    chart_data.iterrows(),
                )
            ]

            fig, ax = plt.subplots(
                figsize=(10, max(3.5, len(chart_data) * 0.65))
            )

            boxplots = ax.boxplot(
                boxplot_data,
                vert=False,
                patch_artist=True,
                showfliers=False,
                widths=0.55,
                medianprops={
                    "color": MEDIAN_COLOR,
                    "linewidth": 2,
                },
                whiskerprops={
                    "color": MEDIAN_COLOR,
                },
                capprops={
                    "color": MEDIAN_COLOR,
                },
            )

            for box in boxplots["boxes"]:
                box.set_facecolor(CHART_COLOR)
                box.set_alpha(0.75)

            ax.set_yticks(np.arange(1, len(labels) + 1))
            ax.set_yticklabels(labels)

            format_salary_axis(ax)
            ax.set_title(f"Salary distribution by role · {chosen_family}")

            ax.grid(
                axis="x",
                linestyle="--",
                alpha=0.3,
            )

            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

        st.caption(
            "Boxes show the 25th–75th percentile range; the line inside each box "
            "marks the median. Whiskers extend to the most extreme values within "
            "1.5 times the interquartile range. Outliers are not displayed."
        )

        st.caption(
            "* Groups with fewer than 20 respondents should be interpreted cautiously."
        )

        display_jobs = job_summary.copy()

        display_jobs["Interpretation"] = display_jobs["small_group"].map({
            True: "Exploratory (n < 20)",
            False: "—",
        })

        display_jobs = display_jobs.drop(
            columns=["small_group"]
        ).rename(
            columns={
                "Role": "Job title",
                "respondents": "Respondents",
                "median": "Median (€)",
                "q1": "Q1 (€)",
                "q3": "Q3 (€)",
            }
        )

        st.dataframe(
            display_jobs,
            hide_index=True,
            use_container_width=True,
        )


# -------------------------------------------------------------------
# 3. Data: mapping and coverage
# -------------------------------------------------------------------

with data_tab:
    st.subheader("Job family mapping")

    st.caption(
        "Roles are grouped into three broad technical families."
    )

    mapping = role_mapping_table(population)

    st.dataframe(
        mapping.rename(
            columns={
                "Role": "Job title",
                "job_family": "Job family",
                "respondents": "Respondents",
            }
        ),
        hide_index=True,
        use_container_width=True,
    )

    st.subheader("Population coverage")

    coverage = family_coverage(population)

    coverage_chart = coverage[
        coverage["respondents"] > 0
    ].copy()

    if not coverage_chart.empty:
        fig, ax = plt.subplots(figsize=(7, 5))

        labels = [
            f"{row.job_family} (n={int(row.respondents)})"
            for row in coverage_chart.itertuples()
        ]

        wedges, _ = ax.pie(
            coverage_chart["respondents"],
            startangle=90,
            counterclock=False,
            wedgeprops={
                "width": 0.42,
                "edgecolor": "white",
            },
        )

        ax.text(
            0,
            0,
            f"{len(population)}\nrespondents",
            ha="center",
            va="center",
            fontsize=12,
            fontweight="bold",
        )

        ax.legend(
            wedges,
            labels,
            title="Classification",
            loc="center left",
            bbox_to_anchor=(1, 0.5),
        )

        ax.set_title("Respondent distribution by job family")

        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.dataframe(
        coverage.rename(
            columns={
                "job_family": "Job family",
                "respondents": "Respondents",
                "share_pct": "Share (%)",
            }
        ),
        hide_index=True,
        use_container_width=True,
    )

    st.caption(
        "Unclassified roles are excluded from the job-family salary comparisons."
    )

    st.subheader("Method")

    st.markdown(
        """
        - Salary comparisons use the median and the 25th–75th percentile range.
        - Salary statistics are hidden for groups with fewer than 10 respondents.
        - Groups with fewer than 20 respondents should be interpreted cautiously.
        - Results describe survey respondents, not the entire French tech workforce.
        """
    )
