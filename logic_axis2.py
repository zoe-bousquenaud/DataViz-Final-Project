"""Axis 2 — Best-paid job families, at comparable experience. Owner: Loane.

Analysis logic of the axis page (pages/2_Job_families.py). No Streamlit in this file.

Question: which job families report the highest salaries, and does the ranking hold when
respondents with the same experience are compared? One family groups several survey roles (`Role`).
"""
import numpy as np
import pandas as pd

import logic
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
        "Solutions engineer, implementation engineer, or forward-deployed engineer",
    ],
    "Data & AI": [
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

FAMILY_ORDER = list(ROLE_FAMILIES)
REFERENCE_FAMILY = "Software engineering"   # the largest family, used as the default comparison

ROLE_TO_FAMILY = {role: family for family, roles in ROLE_FAMILIES.items() for role in roles}

# Roles kept out of the families, with the reason shown in the app.
MANAGEMENT_ROLES = [
    "Engineering manager",
    "Senior executive (C-suite, VP, etc.)",
    "Project manager",
    "Product manager",
    "Founder or entrepreneur",
]
ACADEMIC_ROLES = [
    "Academic researcher",
    "Educator or instructor",
]
EXCLUSION_REASONS = {
    "management": "Management role: the level of responsibility is studied in the main dashboard",
    "academic": "Research or teaching role: not a tech job a recruiter places",
    "other": "Too few respondents to form a family of its own",
}


def exclusion_reason(role):
    """Why a role has no job family ('' when it has one)."""
    if role in ROLE_TO_FAMILY:
        return ""
    if role in MANAGEMENT_ROLES:
        return EXCLUSION_REASONS["management"]
    if role in ACADEMIC_ROLES:
        return EXCLUSION_REASONS["academic"]
    return EXCLUSION_REASONS["other"]


# -------------------------------------------------------------------
# Data preparation and filtering
# -------------------------------------------------------------------

def prepare_axis2(population):
    """Return a copy of the population with a `job_family` column (ordered category, NaN if unclassified)."""
    data = population.copy()
    data["job_family"] = pd.Categorical(data["Role"].map(ROLE_TO_FAMILY), categories=FAMILY_ORDER, ordered=True)
    return data


def filter_selection(population, families=None, experience_bands=None):
    """Return the respondents of the chosen families and experience bands.

    An empty list (or None) means "no filter on this column". Unclassified roles are always left out.
    """
    data = logic.filter_respondents(population, experience_bands or [], [])
    data = data.loc[data["job_family"].notna()]
    if families:
        data = data.loc[data["job_family"].isin(families)]
    return data


# -------------------------------------------------------------------
# Salary summaries
# -------------------------------------------------------------------

def _salary_summary(data, group_columns):
    """Respondents, median, Q1, Q3 per group; statistics hidden below MIN_N_SHOWN, flagged below MIN_N_RELIABLE."""
    columns = group_columns + ["respondents", "median", "q1", "q3", "small_group"]
    if data.empty:
        return pd.DataFrame(columns=columns)
    grouped = data.groupby(group_columns, observed=True)["salary_eur"]
    summary = grouped.agg(
        respondents="count",
        median="median",
        q1=lambda values: values.quantile(0.25),
        q3=lambda values: values.quantile(0.75),
    ).reset_index()
    summary.loc[summary["respondents"] < MIN_N_SHOWN, ["median", "q1", "q3"]] = np.nan
    summary["small_group"] = summary["respondents"] < MIN_N_RELIABLE
    return summary[columns]


def salary_by_family(selection):
    """Salary per job family, highest median first (all experience levels mixed)."""
    summary = _salary_summary(selection.dropna(subset=["job_family"]), ["job_family"])
    summary["job_family"] = summary["job_family"].astype(str)
    return summary.sort_values("median", ascending=False, na_position="last").reset_index(drop=True)


def salary_by_family_and_band(selection):
    """Median and n per experience band x job family (every combination, zeros included)."""
    data = selection.dropna(subset=["job_family", "experience_band"])
    grouped = data.groupby(["experience_band", "job_family"], observed=False)["salary_eur"]
    table = pd.DataFrame({"respondents": grouped.size(), "median": grouped.median()}).reset_index()
    table = table.loc[table["job_family"].isin(data["job_family"].unique())
                      & table["experience_band"].isin(data["experience_band"].unique())]
    table.loc[table["respondents"] < MIN_N_SHOWN, "median"] = np.nan
    table["small_group"] = table["respondents"] < MIN_N_RELIABLE
    table["job_family"] = table["job_family"].astype(str)
    table["experience_band"] = table["experience_band"].astype(str)
    return table.reset_index(drop=True)


def experience_mix(selection):
    """Share of each experience band within each job family (each family sums to 1), with counts."""
    data = selection.dropna(subset=["job_family", "experience_band"])
    counts = pd.crosstab(data["job_family"].astype(str), data["experience_band"].astype(str))
    counts = counts.reindex(index=[f for f in FAMILY_ORDER if f in counts.index],
                            columns=logic.EXPERIENCE_BANDS, fill_value=0)
    shares = counts.div(counts.sum(axis=1), axis=0)
    return shares, counts


def gap_at_equal_experience(selection, family, reference=REFERENCE_FAMILY, iterations=2000, seed=2026):
    """Median salary gap between two job families, band by band and overall at equal experience.

    Within each experience band where both families have at least MIN_N_SHOWN respondents, the gap is
    median(family) - median(reference). The overall gap is the average of these band gaps weighted by the
    number of respondents of the two families in the band, so a difference in experience mix cannot
    create it. 95% intervals come from a bootstrap within each band and family (fixed seed).

    Returns (bands, overall): one row per band where either family has respondents, and a dictionary
    whose values are None when no band has enough respondents.
    """
    rng = np.random.default_rng(seed)
    rows, samples = [], []
    for band in logic.EXPERIENCE_BANDS:
        in_band = selection.loc[selection["experience_band"].eq(band)]
        a = in_band.loc[in_band["job_family"].eq(family), "salary_eur"].to_numpy(dtype=float)
        b = in_band.loc[in_band["job_family"].eq(reference), "salary_eur"].to_numpy(dtype=float)
        if not len(a) and not len(b):
            continue
        row = {"experience_band": band, "family_n": len(a), "reference_n": len(b),
               "gap_eur": np.nan, "ci_low": np.nan, "ci_high": np.nan, "used": False}
        if len(a) >= MIN_N_SHOWN and len(b) >= MIN_N_SHOWN:
            boot = (np.median(rng.choice(a, size=(iterations, len(a))), axis=1)
                    - np.median(rng.choice(b, size=(iterations, len(b))), axis=1))
            low, high = np.quantile(boot, [0.025, 0.975])
            gap = float(np.median(a) - np.median(b))
            row.update(gap_eur=gap, ci_low=float(low), ci_high=float(high), used=True)
            samples.append((len(a) + len(b), gap, boot))
        rows.append(row)
    bands = pd.DataFrame(rows, columns=["experience_band", "family_n", "reference_n", "gap_eur",
                                        "ci_low", "ci_high", "used"])
    if not samples:
        return bands, {"gap_eur": None, "ci_low": None, "ci_high": None, "bands_used": [], "respondents": 0}
    weights = np.array([w for w, _, _ in samples], dtype=float)
    weights /= weights.sum()
    boot_overall = np.sum([w * s for w, (_, _, s) in zip(weights, samples)], axis=0)
    low, high = np.quantile(boot_overall, [0.025, 0.975])
    return bands, {
        "gap_eur": float(np.dot(weights, [g for _, g, _ in samples])),
        "ci_low": float(low),
        "ci_high": float(high),
        "bands_used": bands.loc[bands["used"], "experience_band"].tolist(),
        "respondents": int(sum(w for w, _, _ in samples)),
    }


def compute_axis_kpis(selection, family, reference=REFERENCE_FAMILY):
    """Headline indicators of the page; None when a value cannot be computed."""
    def median_of(name):
        values = selection.loc[selection["job_family"].eq(name), "salary_eur"]
        return float(values.median()) if len(values) >= MIN_N_SHOWN else None

    med_family, med_reference = median_of(family), median_of(reference)
    n = len(selection)
    return {
        "respondents": n,
        "median": float(selection["salary_eur"].median()) if n else None,
        "median_family": med_family,
        "median_reference": med_reference,
        "raw_gap": med_family - med_reference if med_family is not None and med_reference is not None else None,
    }


def salary_by_job(selection, family):
    """Salary per survey role within one job family, highest median first."""
    data = selection.loc[selection["job_family"].eq(family)].dropna(subset=["Role"])
    summary = _salary_summary(data, ["Role"])
    return summary.sort_values("median", ascending=False, na_position="last").reset_index(drop=True)


# -------------------------------------------------------------------
# Mapping and coverage information
# -------------------------------------------------------------------

def role_mapping_table(population):
    """Every observed role, its job family (or 'Not classified') and the reason when it has none."""
    data = population.dropna(subset=["Role"])
    mapping = data.groupby("Role").size().rename("respondents").reset_index()
    mapping["job_family"] = mapping["Role"].map(ROLE_TO_FAMILY).fillna("Not classified")
    mapping["reason"] = mapping["Role"].map(exclusion_reason)
    order = {name: i for i, name in enumerate(FAMILY_ORDER + ["Not classified"])}
    mapping["_order"] = mapping["job_family"].map(order)
    return (mapping.sort_values(["_order", "respondents"], ascending=[True, False])
            .drop(columns="_order")[["job_family", "Role", "respondents", "reason"]]
            .reset_index(drop=True))


def family_coverage(population):
    """Respondents per job family, plus the roles left out (management, research and teaching, other), with shares."""
    total = len(population)
    rows = [{"group": f, "respondents": int(population["job_family"].eq(f).sum())} for f in FAMILY_ORDER]
    unclassified = population.loc[population["job_family"].isna(), "Role"]
    rows.append({"group": "Not classified: management roles",
                 "respondents": int(unclassified.isin(MANAGEMENT_ROLES).sum())})
    rows.append({"group": "Not classified: research and teaching roles",
                 "respondents": int(unclassified.isin(ACADEMIC_ROLES).sum())})
    rows.append({"group": "Not classified: other roles",
                 "respondents": int((~unclassified.isin(MANAGEMENT_ROLES + ACADEMIC_ROLES)).sum())})
    coverage = pd.DataFrame(rows)
    coverage["share"] = coverage["respondents"] / total if total else 0.0
    return coverage
