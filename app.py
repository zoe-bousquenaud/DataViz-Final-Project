"""Entry point of the app: school logo, navigation menu and shared page settings.

Run with:  uv run streamlit run app.py

The main dashboard itself is in overview.py; the five axes stay in pages/.
With st.navigation, Streamlit no longer lists pages/ automatically: the menu is built here.
"""
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent

st.set_page_config(page_title="Tech salaries · France 2026", layout="wide")

# School logo, above the menu (white badge so it reads on light and dark themes)
st.logo(ROOT / "assets" / "ece_logo.png", size="large", icon_image=ROOT / "assets" / "ece_icon.png")

# The five axes: file name in pages/ -> (title in the menu, icon).
# A page whose file does not exist (yet) on this branch is simply left out of the menu.
AXES = {
    "1_Work_setting.py": ("Work setting", ":material/home_work:"),
    "1_Geography.py": ("Geography", ":material/map:"),
    "2_Job_families.py": ("Job families", ":material/work:"),
    "3_Sector_and_employer.py": ("Sector and employer", ":material/domain:"),
    "4_Gender.py": ("Gender", ":material/diversity_3:"),
    "5_International.py": ("International", ":material/public:"),
}

overview = st.Page("overview.py", title="Salary overview", icon=":material/dashboard:", default=True)
axis_pages = [
    st.Page(f"pages/{file}", title=f"{file[0]} · {title}", icon=icon)
    for file, (title, icon) in AXES.items()
    if (ROOT / "pages" / file).exists()
]

navigation = st.navigation({"": [overview], "Deep-dive axes": axis_pages}, expanded=True)
navigation.run()