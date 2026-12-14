"""
app.py — Sri Lanka Dengue Early Warning dashboard

    streamlit run app.py

Reads the files produced by train.py (outputs/), so it starts instantly and needs no training.
The pages live in dashboard/pages.py; charts in dashboard/charts.py; styling in dashboard/theme.py.
"""

from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Dengue Early Warning · Sri Lanka", page_icon="🦟", layout="wide",
                   initial_sidebar_state="auto")

from dashboard import pages, theme, ui  # noqa: E402  (set_page_config must run first)
from dashboard.data import DataError, data_age_weeks  # noqa: E402

st.markdown(theme.CSS, unsafe_allow_html=True)

nav = {}
for section, items in pages.PAGES.items():
    nav[section] = []
    for fn, title, icon, path in items:
        page = st.Page(fn, title=title, icon=icon, url_path=path, default=(path == "overview"))
        pages.PAGE_OBJECTS[path] = page
        nav[section].append(page)
current = st.navigation(nav, position="sidebar")

ASSETS = Path(__file__).parent / "assets"
st.logo(str(ASSETS / "logo.svg"), size="large", icon_image=str(ASSETS / "icon.svg"))

try:
    b = ui.bundle()
except DataError as e:
    ui.page_header("Setup needed", "The model outputs are missing")
    st.error(str(e))
    st.code("pip install -r requirements.txt\npython train.py\nstreamlit run app.py", language="bash")
    st.stop()

with st.sidebar:
    m = b.metrics
    age = data_age_weeks(b.latest)
    st.markdown(
        f'<div class="side-meta"><b>Data to week of {b.latest:%d %b %Y}</b>'
        f'{f" ({age} weeks ago)" if age >= 2 else ""}<br>'
        f'Forecasts to {b.fc.target_week.max():%d %b %Y}<br>'
        f'Backtest {m["test_years"][0]}–{m["test_years"][-1]} · weather {"on" if b.has_weather else "off"}<br>'
        f'<span style="color:{theme.INK_3}">Not an official public-health tool.</span></div>',
        unsafe_allow_html=True)

current.run()
ui.footer()
