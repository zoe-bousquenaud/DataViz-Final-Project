"""Gender and salary analysis, independent of the Streamlit interface."""

import numpy as np
import pandas as pd

from logic import MIN_N_RELIABLE, MIN_N_SHOWN, filter_respondents


COMPARISON_GENDERS = ["Woman", "Man"]


def filter_selection(people, experience_bands, responsibility_levels, roles):
    selection = filter_respondents(people, experience_bands, responsibility_levels)
    if roles:
        selection = selection.loc[selection["Role"].isin(roles)]
    return selection


def gender_summary(selection):
    people = selection.copy()
    people["Gender"] = people["Gender"].fillna("Not answered")
    grouped = people.groupby("Gender", observed=True)["salary_eur"]
    summary = pd.DataFrame({
        "respondents": grouped.size(),
        "median": grouped.median(),
        "q1": grouped.quantile(0.25),
        "q3": grouped.quantile(0.75),
    }).sort_values("respondents", ascending=False)
    summary.loc[summary["respondents"] < MIN_N_SHOWN, ["median", "q1", "q3"]] = np.nan
    summary["small_group"] = summary["respondents"] < MIN_N_RELIABLE
    return summary.reset_index()


def median_gap(selection, iterations=4000, seed=2028):
    women = selection.loc[selection["Gender"].eq("Woman"), "salary_eur"].dropna().to_numpy()
    men = selection.loc[selection["Gender"].eq("Man"), "salary_eur"].dropna().to_numpy()
    if len(women) < MIN_N_SHOWN or len(men) < MIN_N_SHOWN:
        return None

    generator = np.random.default_rng(seed)
    differences = np.empty(iterations)
    for index in range(iterations):
        women_sample = generator.choice(women, size=len(women), replace=True)
        men_sample = generator.choice(men, size=len(men), replace=True)
        differences[index] = np.median(women_sample) - np.median(men_sample)
    lower, upper = np.quantile(differences, [0.025, 0.975])
    return {
        "gap": float(np.median(women) - np.median(men)),
        "lower": float(lower),
        "upper": float(upper),
        "women_n": len(women),
        "men_n": len(men),
        "small_group": min(len(women), len(men)) < MIN_N_RELIABLE,
    }


def comparable_groups(selection, dimensions):
    eligible = selection.loc[selection["Gender"].isin(COMPARISON_GENDERS)]
    grouped = eligible.groupby(dimensions + ["Gender"], observed=True)["salary_eur"]
    counts = grouped.size().unstack("Gender", fill_value=0).reindex(columns=COMPARISON_GENDERS, fill_value=0)
    medians = grouped.median().unstack("Gender").reindex(columns=COMPARISON_GENDERS)
    medians = medians.where(counts >= MIN_N_SHOWN)
    table = pd.DataFrame({
        "women_n": counts["Woman"],
        "men_n": counts["Man"],
        "women_median": medians["Woman"],
        "men_median": medians["Man"],
    })
    table = table.loc[(table["women_n"] > 0) & (table["men_n"] > 0)].copy()
    table["gap"] = table["women_median"] - table["men_median"]
    table["small_group"] = (table["women_n"] < MIN_N_RELIABLE) | (table["men_n"] < MIN_N_RELIABLE)
    return table.reset_index()