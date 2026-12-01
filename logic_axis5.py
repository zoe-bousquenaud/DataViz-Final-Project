"""Analysis logic of axis 5 (international benchmark). No Streamlit in this file.

Question: at the same experience (and profile), how do salaries differ between France,
its neighbours, the Netherlands and the United States?

Population: employed respondents of the selected countries, paid in their country's currency,
annual total compensation between 15k and 300k EUR (the common core's bounds). Every amount is
expressed in EUR: the survey converts each currency to USD at one fixed rate, so USD amounts are
converted back with the survey's own EUR rate. For France this gives exactly the common core's
population (n = 455).
"""
import numpy as np
import pandas as pd

import logic

REFERENCE = "France"

# Country (as written in the survey) -> its currency code, and the short name shown in the app.
LOCAL_CURRENCY = {
    "France": "EUR",
    "Germany": "EUR",
    "Belgium": "EUR",
    "Spain": "EUR",
    "Italy": "EUR",
    "Netherlands": "EUR",
    "Switzerland": "CHF",
    "United Kingdom of Great Britain and Northern Ireland": "GBP",
    "United States of America": "USD",
}
SHORT_NAME = {
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "United States of America": "United States",
}
COUNTRIES = [SHORT_NAME.get(country, country) for country in LOCAL_CURRENCY]
COMPARED_COUNTRIES = [country for country in COUNTRIES if country != REFERENCE]

RESPONSIBILITY = {
    "Individual contributor": "Individual contributor",
    "Individual contributor in a senior or staff-level role": "Senior / staff contributor",
    "People manager": "Manager",
    "Both people manager and individual contributor": "Manager",
}

BOOTSTRAP_ITERATIONS = 1000
SEED = 2026


def eur_to_usd_rate(survey):
    """The fixed EUR -> USD rate used by the survey: median of ConvertedCompYearly / Compensation on euro answers."""
    euro = survey.loc[survey["Currency"].astype("string").str.startswith("EUR", na=False)]
    ratio = (pd.to_numeric(euro["ConvertedCompYearly"], errors="coerce")
             / pd.to_numeric(euro["Compensation"], errors="coerce"))
    return float(ratio.dropna().median())


def build_population(survey, salary_min=logic.SALARY_MIN_EUR, salary_max=logic.SALARY_MAX_EUR):
    """Return the population of axis 5, one row per respondent.

    Columns: ResponseId, country (short name), salary_eur, experience_band, responsibility, Role.
    The table received is never modified.
    """
    rate = eur_to_usd_rate(survey)
    data = survey.loc[survey["Country"].isin(LOCAL_CURRENCY)].copy()
    data["salary_eur"] = pd.to_numeric(data["ConvertedCompYearly"], errors="coerce") / rate
    local_currency = [
        isinstance(currency, str) and currency.startswith(LOCAL_CURRENCY[country])
        for country, currency in zip(data["Country"], data["Currency"])
    ]
    keep = (
        data["Employment"].eq("Employed")
        & pd.Series(local_currency, index=data.index)
        & data["salary_eur"].between(salary_min, salary_max)
    )
    population = data.loc[keep].copy()
    population["country"] = population["Country"].replace(SHORT_NAME)
    population["experience_band"] = pd.cut(
        pd.to_numeric(population["WorkExp"], errors="coerce"),
        bins=[-0.01, 2, 5, 10, 20, np.inf], labels=logic.EXPERIENCE_BANDS,
    )
    population["responsibility"] = pd.Categorical(
        population["ICorPM"].map(RESPONSIBILITY), categories=logic.RESPONSIBILITY_LEVELS
    )
    return population[["ResponseId", "country", "salary_eur", "experience_band", "responsibility", "Role"]]


def main_roles(population, minimum_france=logic.MIN_N_RELIABLE):
    """Roles with at least `minimum_france` respondents in France, largest first (the roles worth filtering on)."""
    counts = population.loc[population["country"].eq(REFERENCE), "Role"].value_counts()
    return counts[counts >= minimum_france].index.tolist()


def filter_population(population, countries, experience_bands, roles, responsibility_levels):
    """Return the respondents that match the reader's choices; France is always kept as the reference.

    An empty list means "no filter on this column". The table received is never modified.
    """
    keep = population["country"].isin([REFERENCE, *countries]) if countries else pd.Series(True, index=population.index)
    if experience_bands:
        keep &= population["experience_band"].isin(experience_bands)
    if roles:
        keep &= population["Role"].isin(roles)
    if responsibility_levels:
        keep &= population["responsibility"].isin(responsibility_levels)
    return population.loc[keep]


def respondents_by_country(selection):
    """Number of respondents per country, in the order of COUNTRIES (0 when absent)."""
    return selection["country"].value_counts().reindex(COUNTRIES, fill_value=0)


def country_medians(selection):
    """Median, Q1, Q3 and n per country, all experience levels mixed; values hidden below MIN_N_SHOWN.

    Sorted by median, lowest first.
    """
    grouped = selection.groupby("country")["salary_eur"]
    table = pd.DataFrame({
        "respondents": grouped.size(),
        "median": grouped.median(),
        "q1": grouped.quantile(0.25),
        "q3": grouped.quantile(0.75),
    })
    table.loc[table["respondents"] < logic.MIN_N_SHOWN, ["median", "q1", "q3"]] = np.nan
    table["small_group"] = table["respondents"] < logic.MIN_N_RELIABLE
    return table.sort_values("median").rename_axis("country").reset_index()


def band_medians(selection):
    """Median and n per country x experience band (long format); median hidden below MIN_N_SHOWN."""
    grouped = selection.groupby(["country", "experience_band"], observed=False)["salary_eur"]
    table = pd.DataFrame({"respondents": grouped.size(), "median": grouped.median()}).reset_index()
    table.loc[table["respondents"] < logic.MIN_N_SHOWN, "median"] = np.nan
    table["small_group"] = table["respondents"] < logic.MIN_N_RELIABLE
    return table


def _bootstrap_medians(values, rng, iterations):
    return np.median(rng.choice(values, size=(iterations, len(values))), axis=1)


def adjusted_gap(selection, country, iterations=BOOTSTRAP_ITERATIONS, seed=SEED):
    """Gap with France at equal experience, in EUR per year.

    Within each experience band: median(country) - median(France); the bands are averaged with France's
    experience mix as weights. Only bands with at least MIN_N_SHOWN respondents on both sides are used.
    95% interval: bootstrap resampling respondents within each band and country.
    """
    france = selection.loc[selection["country"].eq(REFERENCE)]
    other = selection.loc[selection["country"].eq(country)]
    weights = france["experience_band"].value_counts()
    rng = np.random.default_rng(seed)
    total, estimate, boots, bands = 0.0, 0.0, np.zeros(iterations), []
    for band in logic.EXPERIENCE_BANDS:
        f = france.loc[france["experience_band"].eq(band), "salary_eur"].to_numpy()
        o = other.loc[other["experience_band"].eq(band), "salary_eur"].to_numpy()
        if len(f) < logic.MIN_N_SHOWN or len(o) < logic.MIN_N_SHOWN:
            continue
        w = float(weights[band])
        total += w
        estimate += w * (np.median(o) - np.median(f))
        boots += w * (_bootstrap_medians(o, rng, iterations) - _bootstrap_medians(f, rng, iterations))
        bands.append(band)
    raw = other["salary_eur"].median() - france["salary_eur"].median() if len(other) and len(france) else np.nan
    if not bands:
        return {"country": country, "respondents": len(other), "raw_gap": raw,
                "gap": np.nan, "ci_low": np.nan, "ci_high": np.nan, "bands_used": 0}
    low, high = np.quantile(boots / total, [0.025, 0.975])
    return {"country": country, "respondents": len(other), "raw_gap": raw,
            "gap": estimate / total, "ci_low": low, "ci_high": high, "bands_used": len(bands)}


def adjusted_gaps(selection, iterations=BOOTSTRAP_ITERATIONS, seed=SEED):
    """adjusted_gap() for every compared country present in the selection, sorted by gap.

    `verdict` reads the 95% interval: "more than France", "less than France" or "level with France";
    "too few" when no experience band can be compared.
    """
    present = [c for c in COMPARED_COUNTRIES if c in set(selection["country"])]
    table = pd.DataFrame(
        [adjusted_gap(selection, country, iterations, seed) for country in present],
        columns=["country", "respondents", "raw_gap", "gap", "ci_low", "ci_high", "bands_used"],
    )
    table["verdict"] = np.select(
        [table["gap"].isna(), table["ci_low"] > 0, table["ci_high"] < 0],
        ["too few", "more than France", "less than France"],
        default="level with France",
    )
    return table.sort_values("gap", na_position="first").reset_index(drop=True)


def gap_summary(gaps):
    """Counts used in the indicators and titles: how many countries are above, below, level, and the extremes."""
    comparable = gaps.dropna(subset=["gap"])
    above = comparable.loc[comparable["verdict"].eq("more than France")]
    return {
        "compared": len(comparable),
        "above": len(above),
        "below": int(comparable["verdict"].eq("less than France").sum()),
        "level": comparable.loc[comparable["verdict"].eq("level with France"), "country"].tolist(),
        "largest": comparable.iloc[-1].to_dict() if len(comparable) else None,
        "smallest_above": above.iloc[0].to_dict() if len(above) else None,
    }


def band_gaps(selection, country, iterations=BOOTSTRAP_ITERATIONS, seed=SEED):
    """Gap with France in each experience band for one country, with n on both sides and a 95% interval.

    Bands with fewer than MIN_N_SHOWN respondents on either side get no value.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for band in logic.EXPERIENCE_BANDS:
        f = selection.loc[selection["country"].eq(REFERENCE) & selection["experience_band"].eq(band), "salary_eur"].to_numpy()
        o = selection.loc[selection["country"].eq(country) & selection["experience_band"].eq(band), "salary_eur"].to_numpy()
        row = {"experience_band": band, "france_n": len(f), "country_n": len(o),
               "france_median": np.nan, "country_median": np.nan, "gap": np.nan,
               "relative_gap": np.nan, "ci_low": np.nan, "ci_high": np.nan}
        if len(f) >= logic.MIN_N_SHOWN and len(o) >= logic.MIN_N_SHOWN:
            boots = _bootstrap_medians(o, rng, iterations) - _bootstrap_medians(f, rng, iterations)
            row.update(france_median=np.median(f), country_median=np.median(o),
                       gap=np.median(o) - np.median(f), relative_gap=np.median(o) / np.median(f) - 1,
                       ci_low=np.quantile(boots, 0.025), ci_high=np.quantile(boots, 0.975))
        rows.append(row)
    return pd.DataFrame(rows)


def countries_below_france(medians):
    """Countries whose raw median is below France's, from the table of country_medians()."""
    shown = medians.dropna(subset=["median"]).set_index("country")
    if REFERENCE not in shown.index:
        return []
    return shown.index[shown["median"] < shown.loc[REFERENCE, "median"]].tolist()


def widest_band(by_band):
    """The row of band_gaps() with the largest absolute gap, as a dictionary (None when no band is comparable)."""
    valid = by_band.dropna(subset=["gap"])
    return valid.loc[valid["gap"].abs().idxmax()].to_dict() if len(valid) else None


def population_text(selection):
    """The caption every view needs: who, which year, how many respondents."""
    counts = respondents_by_country(selection)
    others = int(counts.drop(REFERENCE).sum())
    return (f"Employed respondents paid in their country's currency, annual total compensation €15k–€300k "
            f"before taxes, in EUR at the survey's fixed rate · 2026 · France n = {int(counts[REFERENCE]):,}, "
            f"compared countries n = {others:,} · source: Stack Overflow Developer Survey 2026 · "
            "volunteers, not all developers · cost of living not taken into account")
