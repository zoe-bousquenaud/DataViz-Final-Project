
import pandas as pd

from logic import MIN_N_RELIABLE, MIN_N_SHOWN


# -------------------------------------------------------------------
# Job family mapping
# -------------------------------------------------------------------

ROLE_FAMILIES = {
    "Software engineering": [
        "Developer, full-stack",
        "Developer, back-end",
        "Developer, front-end",
        "Developer, desktop or enterprise applications",
        "Developer, embedded applications or devices",
        "Developer, mobile",
        "Developer, game or graphics",
        "Developer, QA or test",
        "Software engineer",
        "Architect, software or solutions",
    ],
    "Data & IA": [
        "AI/ML engineer",
        "Applied scientist",
        "Data engineer",
        "Data scientist",
        "Data or business analyst",
    ],
    "Infrastructure, cloud & security": [
        "DevOps engineer or professional",
        "Cloud infrastructure engineer",
        "Site reliability engineer",
        "System administrator",
        "Cybersecurity or InfoSec professional",
        "Support engineer or analyst",
    ],
}

FAMILY_ORDER = [
    "Data & IA",
    "Infrastructure, cloud & security",
    "Software engineering",
]

ROLE_TO_FAMILY = {
    role: family
    for family, roles in ROLE_FAMILIES.items()
    for role in roles
}


# -------------------------------------------------------------------
# Data preparation and filtering
# -------------------------------------------------------------------

def prepare_axis2(population):
    """Add a job-family category to the selected population."""
    data = population.copy()

    data["job_family"] = data["Role"].map(ROLE_TO_FAMILY)

    data["job_family"] = pd.Categorical(
        data["job_family"],
        categories=FAMILY_ORDER,
        ordered=True,
    )

    return data


def filter_selection(population, families=None):
    """Filter the population by the selected job families."""
    data = population.copy()

    if families:
        data = data[data["job_family"].isin(families)]

    return data


# -------------------------------------------------------------------
# Salary summaries
# -------------------------------------------------------------------

def _salary_summary(data, group_columns):
    """
    Calculate respondent counts, median salary and quartiles.

    Salary statistics are hidden for groups with fewer than
    MIN_N_SHOWN respondents.
    """
    columns = group_columns + [
        "respondents",
        "median",
        "q1",
        "q3",
        "small_group",
    ]

    if data.empty:
        return pd.DataFrame(columns=columns)

    grouped = data.groupby(
        group_columns,
        observed=True,
    )["salary_eur"]

    summary = grouped.agg(
        respondents="count",
        median="median",
        q1=lambda values: values.quantile(0.25),
        q3=lambda values: values.quantile(0.75),
    ).reset_index()

    # Hide salary statistics for very small groups.
    hidden = summary["respondents"] < MIN_N_SHOWN
    summary.loc[hidden, ["median", "q1", "q3"]] = pd.NA

    # Groups below the reliability threshold are flagged.
    summary["small_group"] = (
        summary["respondents"] < MIN_N_RELIABLE
    )

    return summary


def salary_by_family(selection):
    """Compare salary levels across job families."""
    summary = _salary_summary(
        selection.dropna(subset=["job_family"]),
        ["job_family"],
    )

    return summary.sort_values(
        "median",
        ascending=False,
        na_position="last",
    ).reset_index(drop=True)


def salary_by_job(selection, family):
    """Compare individual roles within one selected job family."""
    data = selection[
        selection["job_family"] == family
    ].dropna(subset=["Role"])

    summary = _salary_summary(data, ["Role"])

    return summary.sort_values(
        "median",
        ascending=False,
        na_position="last",
    ).reset_index(drop=True)


# -------------------------------------------------------------------
# Mapping and coverage information
# -------------------------------------------------------------------

def role_mapping_table(population):
    """List the observed roles and their assigned job families."""
    data = population.dropna(subset=["Role"]).copy()

    mapping = (
        data.groupby("Role", observed=True)
        .agg(
            respondents=("salary_eur", "count"),
            job_family=("job_family", "first"),
        )
        .reset_index()
    )

    return mapping.sort_values(
        ["job_family", "respondents"],
        ascending=[True, False],
        na_position="last",
    ).reset_index(drop=True)


def family_coverage(population):
    """Show how many respondents are classified into each family."""
    total = len(population)

    classified = (
        population.dropna(subset=["job_family"])
        .groupby("job_family", observed=True)
        .size()
        .rename("respondents")
        .reset_index()
    )

    classified["job_family"] = classified["job_family"].astype(str)

    unclassified_count = population["job_family"].isna().sum()

    unclassified = pd.DataFrame({
        "job_family": ["Unclassified"],
        "respondents": [unclassified_count],
    })

    coverage = pd.concat(
        [classified, unclassified],
        ignore_index=True,
    )

    coverage["share_pct"] = (
        coverage["respondents"] / total * 100
        if total > 0
        else 0
    )

    return coverage
