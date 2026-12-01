"""Axis 1 — Where you work: remote, hybrid or on-site. Owner: Julian.

Analysis logic of the axis page (pages/1_Work_setting.py). No Streamlit in this file.

Question: at comparable experience, do respondents who work remotely, in a hybrid set-up
or on site report different salaries, and how does the work setting change across a career?
"""
import numpy as np
import pandas as pd

import logic

# The five answers of `WorkSetting` in the 2026 survey, from the least to the most remote.
DETAILED_SETTINGS = {
    "In-person": "In-person",
    "Hybrid (some remote, leans heavy to in-person)": "Hybrid, mostly in-person",
    "Hybrid (some in-person, leans heavy to flexibility)": "Hybrid, mostly flexible",
    "Your choice (very flexible, you can come in when you want or just as needed)": "Your choice",
    "Remote": "Remote",
}
DETAILED_ORDER = list(DETAILED_SETTINGS.values())

# Grouped version: three settings, large enough to be compared within experience bands.
GROUPED_SETTINGS = {
    "In-person": "On-site",
    "Hybrid, mostly in-person": "Hybrid or flexible",
    "Hybrid, mostly flexible": "Hybrid or flexible",
    "Your choice": "Hybrid or flexible",
    "Remote": "Fully remote",
}
GROUPED_ORDER = ["On-site", "Hybrid or flexible", "Fully remote"]


def setting_order(detailed=False):
    """The work settings in display order, from on-site to remote."""
    return DETAILED_ORDER if detailed else GROUPED_ORDER


def add_work_setting(population, detailed=False):
    """Return a copy of the population with a `work_setting` column (ordered category).

    Respondents who did not answer `WorkSetting` are dropped. The table received is never modified.
    """
    labels = population["WorkSetting"].map(DETAILED_SETTINGS)
    if not detailed:
        labels = labels.map(GROUPED_SETTINGS)
    out = population.assign(work_setting=pd.Categorical(labels, categories=setting_order(detailed)))
    return out.loc[out["work_setting"].notna()]


def salary_by_setting(selection, detailed=False):
    """Median, Q1, Q3 and n per work setting, in display order (hidden below MIN_N_SHOWN)."""
    table = logic.salary_by_group(selection, "work_setting")
    return table.set_index("work_setting").reindex(setting_order(detailed)).reset_index()


def salary_by_setting_and_band(selection, detailed=False):
    """Median and n per experience band x work setting; medians hidden below MIN_N_SHOWN."""
    grouped = selection.groupby(["experience_band", "work_setting"], observed=False)["salary_eur"]
    table = pd.DataFrame({"respondents": grouped.size(), "median": grouped.median()}).reset_index()
    table = table.loc[table["experience_band"].isin(selection["experience_band"].dropna().unique())]
    table.loc[table["respondents"] < logic.MIN_N_SHOWN, "median"] = np.nan
    table["small_group"] = table["respondents"] < logic.MIN_N_RELIABLE
    table["experience_band"] = pd.Categorical(table["experience_band"], categories=logic.EXPERIENCE_BANDS)
    table["work_setting"] = pd.Categorical(table["work_setting"], categories=setting_order(detailed))
    return table.sort_values(["experience_band", "work_setting"]).reset_index(drop=True)


def setting_mix(selection, detailed=False):
    """Share of each work setting within each experience band (each band sums to 1), with counts."""
    counts = pd.crosstab(selection["experience_band"], selection["work_setting"]).reindex(
        index=[b for b in logic.EXPERIENCE_BANDS if b in set(selection["experience_band"].dropna())],
        columns=setting_order(detailed), fill_value=0)
    shares = counts.div(counts.sum(axis=1), axis=0)
    long = shares.stack().rename("share").reset_index()
    long["respondents"] = counts.stack().to_numpy()
    long["band_total"] = long["experience_band"].map(counts.sum(axis=1))
    return long


def gap_at_equal_experience(selection, group, reference, iterations=2000, seed=2026):
    """Median salary gap between two work settings, band by band and overall at equal experience.

    Within each experience band where both settings have at least MIN_N_SHOWN respondents, the gap is
    median(group) - median(reference). The overall gap is the average of these band gaps weighted by the
    number of respondents of the two settings in the band, so a difference in experience mix between
    the two settings cannot create it. 95% intervals come from a bootstrap that resamples within each
    band and setting (fixed seed).

    Returns (bands, overall): a table with one row per band, and a dictionary (None values if no band
    has enough respondents).
    """
    rng = np.random.default_rng(seed)
    rows, samples = [], []
    for band in logic.EXPERIENCE_BANDS:
        in_band = selection.loc[selection["experience_band"].eq(band)]
        a = in_band.loc[in_band["work_setting"].eq(group), "salary_eur"].to_numpy(dtype=float)
        b = in_band.loc[in_band["work_setting"].eq(reference), "salary_eur"].to_numpy(dtype=float)
        if len(a) < logic.MIN_N_SHOWN or len(b) < logic.MIN_N_SHOWN:
            if len(a) or len(b):
                rows.append({"experience_band": band, f"{group} n": len(a), f"{reference} n": len(b),
                             "gap_eur": np.nan, "ci_low": np.nan, "ci_high": np.nan, "used": False})
            continue
        boot = (np.median(rng.choice(a, size=(iterations, len(a))), axis=1)
                - np.median(rng.choice(b, size=(iterations, len(b))), axis=1))
        low, high = np.quantile(boot, [0.025, 0.975])
        rows.append({"experience_band": band, f"{group} n": len(a), f"{reference} n": len(b),
                     "gap_eur": np.median(a) - np.median(b), "ci_low": low, "ci_high": high, "used": True})
        samples.append((len(a) + len(b), np.median(a) - np.median(b), boot))
    bands = pd.DataFrame(rows)

    if not samples:
        return bands, {"gap_eur": None, "ci_low": None, "ci_high": None, "bands_used": [], "respondents": 0}
    weights = np.array([w for w, _, _ in samples], dtype=float)
    weights /= weights.sum()
    gap = float(np.dot(weights, [g for _, g, _ in samples]))
    boot_overall = np.sum([w * s for w, (_, _, s) in zip(weights, samples)], axis=0)
    low, high = np.quantile(boot_overall, [0.025, 0.975])
    used = bands.loc[bands["used"], "experience_band"].tolist()
    return bands, {"gap_eur": gap, "ci_low": float(low), "ci_high": float(high), "bands_used": used,
                   "respondents": int(sum(w for w, _, _ in samples))}


def compute_axis_kpis(selection, group="Fully remote", reference="On-site"):
    """Headline indicators of the page; None when a value cannot be computed."""
    def median_of(setting):
        values = selection.loc[selection["work_setting"].eq(setting), "salary_eur"]
        return float(values.median()) if len(values) >= logic.MIN_N_SHOWN else None

    med_group, med_reference = median_of(group), median_of(reference)
    n = len(selection)
    return {
        "respondents": n,
        "share_group": float(selection["work_setting"].eq(group).mean()) if n else None,
        "share_reference": float(selection["work_setting"].eq(reference).mean()) if n else None,
        "median_group": med_group,
        "median_reference": med_reference,
        "raw_gap": med_group - med_reference if med_group is not None and med_reference is not None else None,
    }