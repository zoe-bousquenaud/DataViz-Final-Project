"""Analysis logic of the salary app. No Streamlit in this file."""
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

DATA_FILE = Path(__file__).parent / "data" / "survey_results_public.csv"
DATA_URL = ("https://media.githubusercontent.com/media/StackExchange/Survey/main/"
            "packages/archive/2026/survey_results_public.csv")

SALARY_MIN_EUR = 15_000
SALARY_MAX_EUR = 300_000

EXPERIENCE_BANDS = ["0-2", "3-5", "6-10", "11-20", "20+"]
RESPONSIBILITY_LEVELS = ["Individual contributor", "Senior / staff contributor", "Manager"]

MIN_N_SHOWN = 10
MIN_N_RELIABLE = 20

_RESPONSIBILITY = {
    "Individual contributor": "Individual contributor",
    "Individual contributor in a senior or staff-level role": "Senior / staff contributor",
    "People manager": "Manager",
    "Both people manager and individual contributor": "Manager",
}

_COLUMNS = ["ResponseId", "Country", "Employment", "Currency", "Compensation", "WorkExp", "ICorPM"]
AXIS_COLUMNS = ["Role", "Industry", "OrgSize", "Gender", "WorkSetting", "ConvertedCompYearly"]


def ensure_data(path=DATA_FILE):
    """Return the path of the survey file, downloading it first if it is missing.

    The data are never committed: on a fresh clone or on Streamlit Community Cloud, the file is
    fetched once from Stack Overflow's official archive. A file under 1 MB is a Git LFS pointer,
    not the data, so it is downloaded again.
    """
    path = Path(path)
    if not path.exists() or path.stat().st_size < 1_000_000:
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(DATA_URL, path)
    return path


def load_survey(path=DATA_FILE):
    """Return the raw answers of every country, restricted to the columns the app uses."""
    return pd.read_csv(ensure_data(path), usecols=_COLUMNS + AXIS_COLUMNS, low_memory=False)


def load_respondents(path=DATA_FILE):
    """Return the population of the brief, one row per respondent (n = 455).

    France, employed, paid in euros, annual total compensation between 15k and 300k EUR.
    Three derived columns: salary_eur, experience_band, responsibility,
    plus the factors of the axes (Role, Industry, OrgSize, Gender, WorkSetting).
    """
    survey = load_survey(path)

    france = survey.loc[survey["Country"].eq("France")].copy()                 # 794
    france["salary_eur"] = pd.to_numeric(france["Compensation"], errors="coerce")
    employed = france.loc[france["Employment"].eq("Employed")]                 # 565
    in_eur = employed.loc[employed["Currency"].astype("string").str.startswith("EUR", na=False)]  # 552
    with_salary = in_eur.loc[in_eur["salary_eur"].notna()]                     # 467
    population = with_salary.loc[
        with_salary["salary_eur"].between(SALARY_MIN_EUR, SALARY_MAX_EUR)      # 455
    ].copy()

    years = pd.to_numeric(population["WorkExp"], errors="coerce")
    population["experience_band"] = pd.cut(
        years, bins=[-0.01, 2, 5, 10, 20, np.inf], labels=EXPERIENCE_BANDS
    )
    population["responsibility"] = pd.Categorical(
        population["ICorPM"].map(_RESPONSIBILITY), categories=RESPONSIBILITY_LEVELS
    )
    return population[["ResponseId", "salary_eur", "experience_band", "responsibility"]
                      + AXIS_COLUMNS[:-1]]


def filter_respondents(population, experience_bands, responsibility_levels):
    """Return the respondents that match the reader's choices.

    An empty list means "no filter on this column". The table received is never modified.
    """
    keep = pd.Series(True, index=population.index)
    if experience_bands:
        keep &= population["experience_band"].isin(experience_bands)
    if responsibility_levels:
        keep &= population["responsibility"].isin(responsibility_levels)
    return population.loc[keep]


def compute_kpis(selection):
    """Return the indicators of the brief as a dictionary.

    An indicator that cannot be computed (empty selection, band too small) is None.
    """
    salaries = selection["salary_eur"]
    n = len(salaries)

    def band_median(band):
        values = salaries[selection["experience_band"].eq(band)]
        return float(values.median()) if len(values) >= MIN_N_SHOWN else None

    junior, senior = band_median("0-2"), band_median("20+")
    return {
        "respondents": n,
        "median": float(salaries.median()) if n else None,
        "q1": float(salaries.quantile(0.25)) if n else None,
        "q3": float(salaries.quantile(0.75)) if n else None,
        "median_0_2": junior,
        "median_20_plus": senior,
        "experience_gap": senior - junior if junior is not None and senior is not None else None,
    }


def salary_by_experience(selection):
    """Return the table behind the key figure: one row per experience band, in order.

    Median, quartiles, 10th/90th percentiles and n; values hidden below MIN_N_SHOWN.
    """
    grouped = selection.groupby("experience_band", observed=False)["salary_eur"]
    table = pd.DataFrame({
        "respondents": grouped.size(),
        "median": grouped.median(),
        "q1": grouped.quantile(0.25),
        "q3": grouped.quantile(0.75),
        "p10": grouped.quantile(0.10),
        "p90": grouped.quantile(0.90),
    }).reindex(EXPERIENCE_BANDS)
    table["respondents"] = table["respondents"].fillna(0).astype(int)
    table.loc[table["respondents"] < MIN_N_SHOWN, ["median", "q1", "q3", "p10", "p90"]] = np.nan
    table["small_group"] = table["respondents"] < MIN_N_RELIABLE
    return table.rename_axis("experience_band").reset_index()


def salary_grid(selection):
    """Return the main grid of the brief: one row per experience band x responsibility level.

    Median and n per cell; the median is hidden below MIN_N_SHOWN.
    """
    grouped = selection.groupby(["experience_band", "responsibility"], observed=False)["salary_eur"]
    table = pd.DataFrame({"respondents": grouped.size(), "median": grouped.median()}).reset_index()
    table.loc[table["respondents"] < MIN_N_SHOWN, "median"] = np.nan
    return table


def salary_by_group(selection, column):
    """Return median, Q1, Q3 and n of the salary for each value of `column`, largest groups first.

    Shared by the axis pages; values hidden below MIN_N_SHOWN, flagged below MIN_N_RELIABLE.
    """
    grouped = selection.groupby(column, observed=True)["salary_eur"]
    table = pd.DataFrame({
        "respondents": grouped.size(),
        "median": grouped.median(),
        "q1": grouped.quantile(0.25),
        "q3": grouped.quantile(0.75),
    }).sort_values("respondents", ascending=False)
    table.loc[table["respondents"] < MIN_N_SHOWN, ["median", "q1", "q3"]] = np.nan
    table["small_group"] = table["respondents"] < MIN_N_RELIABLE
    return table.reset_index()