# DataViz-Final-Project

LEAD QUESTION : Pour un profil tech donné en France, quel salaire annuel le marché paie-t-il en 2026, et quels facteurs le font le plus varier ?

QUELS FACTEURS EXPLIQUENT LES DIFFERENCES DE REMUNERATION ENTRE LES PROFESSIONNELS DE LA TECH EN FRANCE ?
V2 = QUELLES SONT LES PRINCIPALES DISPARITES DE REMUNERATION ENTRE LES PROFESSIONNELS DE LINFORMATIQUE EN FRANCE ?

==> quel salaire pour quel profil ? (MESSAGE A FAIRE PASSER)
=> faire segmentation pour voir si on peut regrouper en profil couplé avec un salaire moyen

axis1 -> disparités géographique des rémunérations, quelles régions/villes ont les salaires les plus élevés (Julian)
axis2 -> les métiers qui gagnent le plus dans la tech (1 métier englobe plusieurs jobs) (Loane)
axis3 -> influence du secteur d'activité et de l'entreprise sur les salaires (Flavien)
axis4 -> les inégalités salariales entre genre? (Nina)
axis5 -> à meme experience/profil quelle est la différence de salaire entre pays ? (Zoé)

------------------------------------------------------------------------------------------------------------------

# Salaries in French Tech, 2026 — Project documentation

A Streamlit analytics app built on the **Stack Overflow Developer Survey 2026** for a sponsor of the French market. This section documents what has been done so far: the framing, the shared analysis population, the four investigation notebooks, the main brief, and the common core of the Streamlit app (main dashboard).

## 1. Subject

| | |
|---|---|
| **Theme** | Salaries |
| **Sponsor** | A Paris-based tech recruitment firm |
| **Decision to inform** | Which salary range to recommend to a client employer for a given profile, and what to tell a candidate |
| **Lead question** | For a given tech profile in France, what annual salary do 2026 Stack Overflow respondents report, and which factors make it vary the most? |
| **Question of the main dashboard** | What salary for which profile? |
| **Message of the main dashboard** | *Price a profile on seniority first*: experience sets the salary anchor, and beyond ten years the level of responsibility decides. Median salaries by experience band and responsibility level, with the number of respondents behind each figure |

The question is worded "respondents report" rather than "the market pays": the respondents are volunteers who answered an online survey, so the figures describe them, never all developers in France (rigour requirement 3 of the project brief).

### The five axes of deeper analysis

| Axis | Question | Owner | Branch | Page |
|---|---|---|---|---|
| 1. Work setting | Where people work: at comparable experience, do fully remote, hybrid and on-site respondents report different salaries? (reframed from geography: no French region or city in the data) | Julian | `axe-julian` | `pages/1_Work_setting.py` |
| 2. Job families | Which job families earn the most (one family groups several roles), at comparable experience | Loane | `axe-loane` | `pages/2_Job_families.py` |
| 3. Sector and employer | Influence of the industry and of the company (size, type) on salaries, at comparable experience | Flavien | `axe_flavien` | `pages/3_Sector_and_employer.py` |
| 4. Gender | Pay gap between women and men, and whether it remains at comparable experience and role | Nina | `axe_nina` | `pages/4_Gender.py` |
| 5. International | At the same experience and profile, how salaries differ between countries | Zoé | `axis_zoe` | `pages/5_International.py` |

The main brief and dashboard deliberately do **not** answer the axes' questions: they set the common anchor (experience and responsibility) that each axis compares its factor with.

> **Why axis 1 was reframed:** the 2026 file records the country of residence only, with **no French region or city**, so regional pay cannot be measured (see notebook 1, section 1.2). The axis keeps the idea of *where* people work, through the `WorkSetting` question: fully remote, hybrid or on site.

## 2. Repository structure

```
DataViz-Final-Project/
├── data/                         # survey files, downloaded, never committed
├── notebooks/
│   ├── Investigation Notebooks/  # 1. Frame · 2. Explore · 3. Test · 4. Message
│   ├── Brief/
│   │   └── brief_salaires_stack_overflow.ipynb
│   └── verif_environment_0.ipynb
├── outputs/
│   └── brief_salaires/           # figures and evidence table written by the brief
├── assets/                       # ECE school logo shown above the menu (ece_logo.png, ece_icon.png)
├── pages/                        # one Streamlit page per axis (1 to 5)
├── tools/
│   ├── check_environment.py      # checks Python and the libraries
│   └── download_data.py          # downloads the 2026 survey into data/
├── app.py                        # entry point: school logo and navigation menu (st.logo, st.navigation)
├── overview.py                   # Streamlit main dashboard "Salary overview" (interface only)
├── logic.py                      # shared analysis logic: population, filters, indicators (no Streamlit)
├── logic_axis1.py … logic_axis5.py  # calculations of each axis (no Streamlit)
├── shared.py                     # Streamlit helpers shared by every page: cached loading, population caption
├── pyproject.toml                # dependencies (managed with uv), Streamlit included
├── uv.lock
└── .python-version               # Python 3.12
```

The main dashboard is built (`overview.py` + `logic.py`). `app.py` is only the entry point: it shows the school logo and builds the menu, with the main dashboard first (*Salary overview*) and the five axes grouped under *Deep-dive axes*. The five axis pages exist in `pages/` and are filled by their owners; each axis puts its own calculations in a `logic_axisN.py` module (no Streamlit inside). The architecture of the app is documented in section 7.

## 3. Getting started from a fresh clone

Requirements: [uv](https://docs.astral.sh/uv/) and Git. On Windows, work in WSL.

```bash
git clone https://github.com/zoe-bousquenaud/DataViz-Final-Project.git
cd DataViz-Final-Project
uv sync                                   # creates .venv with Python 3.12 and the locked dependencies
uv run python tools/check_environment.py  # optional: checks the environment
uv run python tools/download_data.py      # downloads the survey into data/ (about 120 MB)
```

**Run the app:**

```bash
uv run streamlit run app.py               # opens on http://localhost:8501
```

On WSL, if the browser does not open by itself (`gio: Operation not supported`), open http://localhost:8501 by hand. Stop the app with `Ctrl+C`.

The app always starts from `app.py`, which builds the menu. Because the menu uses `st.navigation`, Streamlit no longer lists `pages/` by itself: a new page only appears once it is declared in the `AXES` dictionary of `app.py` (a page whose file does not exist on the current branch is simply left out of the menu).

**Run the notebooks:**

```bash
uv run jupyter lab                        # or open the notebooks in VS Code with the .venv kernel
```

Then run the notebooks in order (`Restart` → `Run All`). Every notebook finds the `data/` folder by walking up from its own location, so it works from any subfolder of `notebooks/`.

**`FileNotFoundError: .../data/survey_results_public.csv`** means the data have not been downloaded on this machine (they are never in Git): run `uv run python tools/download_data.py` from the project root. If the file exists but weighs only a few bytes, it is a Git LFS pointer, not the data: delete it and run the script again.

## 4. Data

| | |
|---|---|
| **Source** | Stack Overflow Developer Survey 2026, official archive on GitHub (`StackExchange/Survey`, folder `packages/archive/2026`) |
| **Files** | `survey_results_public.csv` (answers, 30,903 rows × 212 columns) and `survey_results_schema.csv` (questions) |
| **Download address** | `https://media.githubusercontent.com/media/StackExchange/Survey/main/packages/archive/2026/<file>`, not the "raw" link, which only returns a Git LFS pointer |
| **Unit of observation** | One respondent (`ResponseId`, unique) |
| **Salary column** | `Compensation`: annual total compensation (salary, bonuses, perks) before taxes, as typed, in the respondent's currency. Kept **in euros** for France. `ConvertedCompYearly` (USD) is only used to compare countries |
| **Not in the data** | French region or city; response date; job title or grade |
| **2025 comparison** | Not used so far. Any comparison with 2025 will need an explicit harmonisation of questions and answers, written in this repository |

### Shared analysis population

Decided by the group and used by every notebook:

| Step | Respondents |
|---|---:|
| Living in France | 794 |
| Employed (`Employment == "Employed"`; freelancers kept aside) | 565 |
| Paid in euros (`Currency` starts with `EUR`) | 552 |
| Salary reported | 467 |
| **Salary between €15,000 and €300,000** | **455** |

The bounds remove 11 amounts below €15,000 (as low as €54, most likely monthly salaries typed in the annual box) and one value of €320,000.

**Shared conventions:** medians rather than means (long right tail); **n shown everywhere**; groups under 10 respondents hidden, under 20 flagged; experience bands 0–2, 3–5, 6–10, 11–20, 20+ years (`WorkExp`); 95% bootstrap intervals for differences in medians; every figure states its source, population, year and n.

## 5. Investigation (notebooks 1–4)

All four notebooks are in `notebooks/Investigation Notebooks/`.

### 1. Frame the Question and Get to Know the Data

- Framing: sponsor, decision, lead question, big idea, sub-questions for the five axes, and questions outside the scope of the data (regional pay, causes).
- Data biography: who produced the data, how, over which period, who is missing.
- Choice of the salary column (`Compensation` in EUR) and the population funnel above.
- A first look, factor by factor, and a question storm scored by impact × feasibility.

**Big idea (hypothesis):** seniority (years of experience and the step from individual contributor to senior or manager) goes with much larger salary differences than company size or sector; a profile should first be priced on its seniority.

### 2. Explore Widely: I Notice, I Wonder

Quick figures and an exploration journal of 11 entries, each with a factual observation and an open question. Main notes:

- Median €54,000, interquartile range €42,000–€73,500 (n = 455).
- The median rises in every experience band, from €32,500 (0–2 years, n = 25) to €75,000 (20+, n = 87), with a wide spread inside each band.
- Roles are very unequal in size: full-stack developers dominate; most other roles have fewer than 20 respondents, so roles must be grouped into families.
- Company-size medians are not monotonic; the raw gender comparison rests on 397 men and 29 women.
- A usable salary is given by 80% of employed respondents but 12% of students: missing salaries are not random.

### 3. Put It to the Test

| Lead | Test | Result |
|---|---|---|
| Pay rises with experience | 20+ vs 0–2 years, bootstrap interval | **+€42,500** (95% CI €31,000 to €50,000); holds within full-stack developers |
| Roles differ at equal experience | Full-stack vs back-end within each band | Intervals include zero at 3–5 and 6–10 years; back-end +€12,610 at 11–20 years, borderline |
| Gender gap | Raw gap, then within role × experience cells | Raw −€5,200 (CI −€15,000 to +€5,000); no comparable cell with 5+ women: **inconclusive** |
| Outliers and population choices | Trim, winsorize, add freelancers, remove bounds, broader bands | Median unchanged; experience gradient holds in every variant |

### 4. From Finding to Message: Three Claim Figures

A first brief and three figures: median and interquartile range by experience band; full-stack minus back-end difference within bands; share of usable salaries by employment status.

## 6. Main brief (`notebooks/Brief/brief_salaires_stack_overflow.ipynb`)

The brief turns the investigation into one message for the sponsor. It uses the same population (n = 455) and adds the test the investigation had not run: **does responsibility (`ICorPM`) separate salaries within the same experience band?** Responsibility is grouped into individual contributor, senior/staff contributor and manager (people manager, or both).

**Message:** price a profile on seniority first. Experience sets the anchor; beyond ten years, the level of responsibility decides what happens.

| Figure | Claim |
|---|---|
| 1 | One France-wide median (€54k) hides a gap of €42.5k between the first two years and 20+ years |
| 2 | After ten years, the median of individual contributors barely moves (€50k → €55k); senior/staff contributors reach €75k and managers €80k at 20+ years |
| 3 | Experience is an anchor, not a price: in every band, 19% to 28% of respondents earn more than the median of the next band |

Key tests: at 11–20 years, senior/staff contributors report €12,000 more than individual contributors and managers €16,000 more, both with intervals above zero; at 20+ years the gaps are larger but rest on 25–31 respondents per group and their intervals reach zero.

**Recommendation:** build the main grid of the dashboard on experience band × responsibility level, with the median, the interquartile range and n in each cell; each axis then measures its factor against this grid.

**Outputs** (written to `outputs/brief_salaires/` when the notebook runs): `figure_1.png`, `figure_2.png`, `figure_3.png`, and `evidence_salaires.csv` (claim ladder: observation, pattern, hypothesis, recommendation).

## 7. App architecture

The analysis is separated from the interface: `logic.py` (and each `logic_axisN.py`) decides what is true and contains no Streamlit; `overview.py` and the axis pages decide what is shown and how, and compute no number themselves. `app.py` only holds the navigation (logo, menu, page settings), and `shared.py` the Streamlit helpers every page needs.

### Features and the code that carries them

| Feature | File | Functions / Streamlit calls |
|---|---|---|
| Entry point, school logo and menu | `app.py` | `st.set_page_config`, `st.logo` (ECE logo from `assets/`), `st.Page` for each page, `st.navigation` with two sections: the main dashboard, then *Deep-dive axes* |
| Loading of the survey | `logic.py` | `load_survey()`: reads only the columns the app uses, for every country |
| Shared population (n = 455) | `logic.py` | `load_respondents()`: applies the funnel, adds `salary_eur`, `experience_band`, `responsibility`, keeps the factors of the axes (`Role`, `Industry`, `OrgSize`, `Gender`, `WorkSetting`) |
| Filtering by the reader | `logic.py` | `filter_respondents(population, experience_bands, responsibility_levels)`: an empty list means "no filter" |
| Indicators | `logic.py` | `compute_kpis(selection)`: respondents, median, Q1, Q3, gap 20+ vs 0–2; `None` when it cannot be computed |
| Key figure table | `logic.py` | `salary_by_experience(selection)`: median, Q1–Q3, P10–P90 and n per band, hidden below 10 respondents |
| Experience × responsibility grid | `logic.py` | `salary_grid(selection)`: median and n per cell, hidden below 10 respondents |
| Cached loading and population caption | `shared.py` | `get_respondents()`, `get_survey()` (`@st.cache_data`), `population_caption(n)`, `too_few(n)` |
| Header (message, population, source) | `overview.py` | `st.set_page_config`, `st.title`, `st.caption`, About in `st.sidebar` |
| Filters and reset | `overview.py` | `st.select_slider` (experience), `st.multiselect` (responsibility), `st.button` + `reset_filters()` |
| Minimum sample size | `overview.py` | below 20 respondents: `st.warning` + `st.stop()`, nothing is drawn |
| Main dashboard | `overview.py` | tabs *The finding* (4 `st.metric` + key figure with `st.pyplot`), *Explore* (`st.line_chart` of the grid), *Data* (`st.dataframe`) |
| Axis pages | `pages/1_…py` to `pages/5_…py` | one page per axis, declared in the menu of `app.py`, with its own filters and views; calculations in `logic_axisN.py` |

### Data flow

```
app.py  (entry point)  ── st.logo + st.navigation ──► overview.py (Salary overview) or pages/N_….py (Deep-dive axes)

data/survey_results_public.csv  (downloaded by tools/download_data.py, never committed)
        │  logic.load_survey()                 columns used by the app, every country
        ├──────────────────────────────────►  shared.get_survey() (cached) ──► axis 5 (international)
        │  logic.load_respondents()            France → employed → EUR → salary → €15k–€300k
        ▼
population (455 rows)  ── shared.get_respondents() (cached) ──► main dashboard and axes 1 to 4
        │  logic.filter_respondents()          reader's choices from the sidebar
        ▼
selection
        │  logic.compute_kpis() · logic.salary_by_experience() · logic.salary_grid() · logic_axisN.*
        ▼
views: indicators, figures, tables  (each with its n and population in the caption)
```

### Cache and session state

| What | Where | Why |
|---|---|---|
| The population (455 rows) | `@st.cache_data` on `shared.get_respondents()` | Read once for the whole server and shared by every page (≈ 0.17 s without cache, ≈ 0 s with); `cache_data` because it is a value computed from a public file, not a connection |
| The survey of every country | `@st.cache_data` on `shared.get_survey()` | Same reason, for the international axis |
| Filtering and indicators | not cached | Under a millisecond on 455 rows; caching every filter combination would fill memory for no gain |
| `filters_version` | `st.session_state` | Counter in the keys of the widgets of the main dashboard: the reset button increments it, so the widgets come back to their default values |
| `axisN_filters_version` | `st.session_state` | Same counter for each axis page (`axis1_filters_version`, `axis2_filters_version`, …), so resetting one page leaves the others unchanged |
| `reruns` | `st.session_state` | Debug counter of the reruns of the script |

After a change in `logic.py`, clear the cache (key `C` in the page) so that the app takes it into account.

### Key design choices of the main dashboard

- **Default view = the brief:** with no filter touched, the reader sees all 455 respondents and the finding of the brief. The full experience range means "no filter", so the one respondent without `WorkExp` stays in.
- **Minimum of 20 respondents:** robust standard deviation of salaries ≈ €23k (IQR / 1.35); margin ≈ 2 × sd / √n; for a margin of about €10k (the gap between neighbouring experience bands), n ≥ 21, hence 20, the group convention. Inside the figure, bands under 10 are not drawn and bands under 20 are in light grey with their n.
- **Titles that stay true:** the page title states the message (true for the default view); the figure title states the 20+ vs 0–2 gap only when both bands have enough respondents, otherwise it becomes descriptive.
- **One entry point for the menu:** `app.py` builds the navigation once (logo, *Salary overview*, *Deep-dive axes*), so every page shares the same menu and the dashboard itself stays in `overview.py`.
- **Two kinds of charts:** the key figure in matplotlib (full control: message title, accent colour, values and n on the bars, as in the brief); the exploration view as a native Streamlit chart (interactive).

## 8. Working as a group

- The common core (data loading, population, shared logic, main dashboard, empty axis pages) is built together on `main`.
- Each axis lives on its own branch (`axe-julian`, `axe-loane`, `axe_flavien`, …), carried by its owner, then merged into `main` through a pull request.
- To avoid conflicts, each owner only edits their own page in `pages/` and their own `logic_axisN.py`; `logic.py`, `shared.py`, `app.py` (menu), `overview.py` (main dashboard) and `assets/` change only on `main`, after the group agrees.
- Before working on an axis branch, bring the latest `main` into it: `git checkout <branch>` then `git merge main`.
- Data are never committed: each member downloads them with `tools/download_data.py`.

## 9. Limitations

- Volunteers who answered an online survey: results describe the respondents, never all developers in France.
- About one employed respondent in five gives no usable salary, and missing salaries are not random.
- Self-reported amounts; no French region or city; no job title or grade.
- Small groups: many role × experience cells have fewer than 20 respondents.
- Observational data: associations, not causes.

## Axis documentation

### Axis 2 — Job families (Loane)

This axis investigates salary differences between technical job families and their specializations in France.

Three job families are defined by grouping related roles:
- **Software engineering**
- **Data & AI**
- **Infrastructure, cloud & security**

The analysis has three parts:
1. Compare median annual salaries across the three job families, with the interquartile range and respondent counts.
2. Compare salary distributions between individual roles within a selected family.
3. Document the role-to-family mapping and the coverage of the classification.

The analysis uses the shared French respondent population (n = 455). Salary statistics are hidden for groups with fewer than 10 respondents; groups with fewer than 20 are flagged as exploratory.

The results are descriptive: salary differences are not adjusted for experience, and they should not be interpreted as the isolated effect of a job family. The purpose of this axis is to add detail about occupations and specializations, complementing the main brief's focus on experience and responsibility.

**Implementation:** `logic_axis2.py` contains the role mapping, filtering and salary calculations; `pages/2_Job_families.py` contains the Streamlit interface and visualizations.

## Credits

Data: Stack Overflow Developer Survey 2026, published by Stack Overflow under the Open Database License (ODbL).