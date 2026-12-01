"""Logic of axis 3: influence of the sector and of the company size on salaries.
 Uses the shared population of logic.py (n = 455).
"""
import numpy as np
import pandas as pd

import logic


SECTOR_FAMILIES = [ # Sector families: the 16 industries of the survey are too small one by one (many under 20),
# so they are grouped into families of comparable activity.
    "IT services and consulting",
    "Software development",
    "Finance",
    "Industry, energy and engineering",
    "Retail, media and health",
    "Public sector, education and research",
    "Other",
]


SIZE_GROUPS = ["Under 20", "20 to 499", "500 to 4,999", "5,000 or more"] # Company sizes, from the smallest to the largest, grouped so that each group has enough respondents
_SIZE = {
    "Less than 20 employees": "Under 20",
    "20 to 99 employees": "20 to 499",
    "100 to 499 employees": "20 to 499",
    "500 to 999 employees": "500 to 4,999",
    "1,000 to 4,999 employees": "500 to 4,999",
    "5,000 to 9,999 employees": "5,000 or more",
    "10,000 or more employees": "5,000 or more",
}


FOCUS_SECTOR = "IT services and consulting" # IT services and consulting firms against all other sectors (main comparison of the axis, because it is the largest sector and the one with the highest median salary).            


def _sector_family(industry):
    """Map one answer of `Industry` to its family (None when the answer is missing)."""
    if pd.isna(industry):
        return None
    text = str(industry)
    if text.startswith("IT services"):
        return "IT services and consulting"
    if text.startswith("Software development"):
        return "Software development"
    if text.startswith(("Banking", "Fintech", "Insurance")):
        return "Finance"
    if text.startswith(("Manufacturing", "Energy", "Utilities", "Engineering", "Transportation")):
        return "Industry, energy and engineering"
    if text.startswith(("Retail", "Media", "Healthcare")):
        return "Retail, media and health"
    if text.startswith(("Government", "Education", "Scientific research")):
        return "Public sector, education and research"
    return "Other"


def add_employer_groups(population):
    """Return a copy of the population with two derived columns: sector_family and size_group."""
    data = population.copy()
    data["sector_family"] = pd.Categorical(data["Industry"].map(_sector_family), categories=SECTOR_FAMILIES)
    data["size_group"] = pd.Categorical(data["OrgSize"].map(_SIZE), categories=SIZE_GROUPS)
    return data


def filter_employers(data, experience_bands, sector_families, size_groups):
    """Return the respondents that match the reader's choices. An empty list means "no filter"."""
    keep = pd.Series(True, index=data.index)
    if experience_bands:
        keep &= data["experience_band"].isin(experience_bands)
    if sector_families:
        keep &= data["sector_family"].isin(sector_families)
    if size_groups:
        keep &= data["size_group"].isin(size_groups)
    return data.loc[keep]


def _summary(selection, column, order):
    """Median, Q1, Q3 and n per group, in the given order; values hidden below MIN_N_SHOWN."""
    grouped = selection.groupby(column, observed=False)["salary_eur"]
    table = pd.DataFrame({
        "respondents": grouped.size(),
        "median": grouped.median(),
        "q1": grouped.quantile(0.25),
        "q3": grouped.quantile(0.75),
    }).reindex(order)
    table["respondents"] = table["respondents"].fillna(0).astype(int)
    table.loc[table["respondents"] < logic.MIN_N_SHOWN, ["median", "q1", "q3"]] = np.nan
    table["small_group"] = table["respondents"] < logic.MIN_N_RELIABLE
    return table.rename_axis(column).reset_index()


def salary_by_sector(selection):
    """Median salary per sector family, highest median first (hidden groups at the end)."""
    table = _summary(selection, "sector_family", SECTOR_FAMILIES)
    return table.sort_values("median", ascending=False, na_position="last").reset_index(drop=True)


def salary_by_size(selection):
    """Median salary per company size group, from the smallest to the largest company."""
    return _summary(selection, "size_group", SIZE_GROUPS)


def bootstrap_median_difference_ci(first, second, iterations=4000, seed=2026):
    """95% bootstrap interval for median(first) - median(second), as in the notebooks."""
    first = np.asarray(first, dtype=float)
    second = np.asarray(second, dtype=float)
    rng = np.random.default_rng(seed)
    differences = (
        np.median(rng.choice(first, size=(iterations, len(first))), axis=1)
        - np.median(rng.choice(second, size=(iterations, len(second))), axis=1)
    )
    return np.quantile(differences, [0.025, 0.975])


def focus_gap_by_experience(selection):
    """IT services and consulting vs all other sectors, within each experience band.

    One row per band: n and median of each side, the difference, and its 95% bootstrap interval.
    The difference is computed only when both sides have at least MIN_N_SHOWN respondents.
    """
    known = selection.loc[selection["sector_family"].notna()]
    rows = []
    for band in logic.EXPERIENCE_BANDS:
        in_band = known.loc[known["experience_band"].eq(band)]
        focus = in_band.loc[in_band["sector_family"].eq(FOCUS_SECTOR), "salary_eur"]
        others = in_band.loc[in_band["sector_family"].ne(FOCUS_SECTOR), "salary_eur"]
        row = {"experience_band": band, "focus_n": len(focus), "others_n": len(others),
               "focus_median": np.nan, "others_median": np.nan,
               "difference": np.nan, "ci_low": np.nan, "ci_high": np.nan}
        if len(focus) >= logic.MIN_N_SHOWN and len(others) >= logic.MIN_N_SHOWN:
            low, high = bootstrap_median_difference_ci(focus, others)
            row.update(focus_median=focus.median(), others_median=others.median(),
                       difference=focus.median() - others.median(), ci_low=low, ci_high=high)
        rows.append(row)
    return pd.DataFrame(rows)


def compute_axis3_kpis(selection):
    """Indicators of the axis as a dictionary; None when an indicator cannot be computed.

    raw_gap: median of IT services and consulting minus median of all other sectors.
    gap_at_equal_experience: average of the within-band differences, weighted by the size of each band
    (only bands where both sides have at least MIN_N_SHOWN respondents).
    """
    known = selection.loc[selection["sector_family"].notna()]
    focus = known.loc[known["sector_family"].eq(FOCUS_SECTOR), "salary_eur"]
    others = known.loc[known["sector_family"].ne(FOCUS_SECTOR), "salary_eur"]
    enough = len(focus) >= logic.MIN_N_SHOWN and len(others) >= logic.MIN_N_SHOWN

    gaps = focus_gap_by_experience(selection).dropna(subset=["difference"])
    weights = gaps["focus_n"] + gaps["others_n"]
    return {
        "respondents": len(selection),
        "with_sector": len(known),
        "focus_n": len(focus),
        "focus_median": float(focus.median()) if len(focus) else None,
        "others_median": float(others.median()) if len(others) else None,
        "raw_gap": float(focus.median() - others.median()) if enough else None,
        "gap_at_equal_experience": float(np.average(gaps["difference"], weights=weights)) if len(gaps) else None,
        "bands_compared": len(gaps),
    }