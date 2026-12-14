"""Small HTML building blocks and Streamlit helpers shared by the pages."""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from . import theme as T
from .data import Bundle, DataError, data_age_weeks, display, load_bundle


@st.cache_data(show_spinner="Loading model outputs…")
def _cached_bundle(_mtime_key: tuple) -> Bundle:
    return load_bundle()


def bundle() -> Bundle:
    """Cached outputs; the cache refreshes automatically when train.py rewrites the files."""
    from . import data as D
    key = (str(D.OUT),) + tuple((D.OUT / f).stat().st_mtime if (D.OUT / f).exists() else 0 for f in D.REQUIRED)
    return _cached_bundle(key)


def page_header(eyebrow: str, title: str, text: str = ""):
    st.markdown(f'<div class="page-head"><div class="eyebrow">{eyebrow}</div><h1>{title}</h1>'
                + (f"<p>{text}</p>" if text else "") + "</div>", unsafe_allow_html=True)


def card(title: str, sub: str | None = None):
    st.markdown(f'<div class="card-title">{title}</div>' + (f'<div class="card-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def kpis(items: list[dict]):
    """items: dicts with label, value, sub (optional), color (optional), good (bool)."""
    cells = []
    for it in items:
        style = f'style="--kc:{it["color"]}"' if it.get("color") else ""
        sub_cls = "sub good" if it.get("good") else "sub"
        cells.append(f'<div class="kpi" {style}><div class="label">{it["label"]}</div>'
                     f'<div class="value">{it["value"]}</div><div class="{sub_cls}">{it.get("sub", "")}</div></div>')
    st.markdown(f'<div class="kpis" style="--n:{len(items)}">' + "".join(cells) + "</div>", unsafe_allow_html=True)


def badge(level: str) -> str:
    a = T.ALERT[level]
    return (f'<span class="badge" style="background:{a["soft"]};color:{a["text"]};border-color:{a["color"]}55">'
            f'{a["icon"]} {level}</span>')


def banner(text: str, color: str, soft: str, fg: str, icon: str = "i"):
    st.markdown(f'<div class="banner" style="background:{soft};border-color:{color}55;color:{fg}">'
                f'<span class="ic">{icon}</span><span>{text}</span></div>', unsafe_allow_html=True)


def info(text: str):
    banner(text, T.ACCENT, "rgba(45,212,191,.07)", "#BDEFE6", "ⓘ")


def warn(text: str):
    a = T.ALERT["Elevated"]
    banner(text, a["color"], a["soft"], a["text"], "!")


def staleness_notice(b: Bundle):
    """Honest note when the latest reported week is old: the 'forecast' weeks may already be past."""
    age = data_age_weeks(b.latest)
    last_target = b.fc.target_week.max()
    if age >= 4:
        warn(f"<b>Surveillance data ends with the week of {b.latest:%d %b %Y}</b> ({age} weeks ago). "
             f"Forecasts run to {last_target:%d %b %Y}, so they show what the model expected from that point; "
             "they are not a current outlook. Re-run <code>fetch_dengue.py</code> and <code>train.py</code> "
             "when newer reports are published.")


def risk_rows(tbl: pd.DataFrame) -> str:
    rows = []
    for r in tbl.itertuples():
        a = T.ALERT[r.alert]
        ratio = r.ratio if pd.notna(r.ratio) else None
        width = min((ratio or 0) / 2, 1) * 100          # full bar = 2x the usual upper level
        upper = f"{r.upper:,.0f}" if pd.notna(r.upper) else "n/a"
        ratio_txt = f"{ratio:.1f}× usual upper ({upper})" if ratio is not None else "no usual level"
        rows.append(
            f'<div class="drow" style="border-left-color:{a["color"]}">'
            f'<div><div class="n">{escape(r.name)}</div><div class="m">{ratio_txt} · latest {r.cases_latest:,.0f}</div></div>'
            f'<div><div class="v">{r.point:,.0f}</div><div class="m" style="text-align:right">{r.low:,.0f}–{r.high:,.0f}</div></div>'
            f'<div class="meter"><span style="width:{width:.0f}%;background:{a["color"]}"></span><i></i></div>'
            f'<div style="grid-column:1/-1">{badge(r.alert)}</div></div>')
    return '<div class="dlist">' + "".join(rows) + "</div>"


def district_select(b: Bundle, key: str = "district", label: str = "District"):
    """District picker shared across pages (remembers the choice)."""
    options = b.districts
    if st.session_state.get("district_choice") not in options:
        st.session_state["district_choice"] = "Colombo" if "Colombo" in options else options[0]
    choice = st.selectbox(label, options, index=options.index(st.session_state["district_choice"]),
                          format_func=display, key=key)
    st.session_state["district_choice"] = choice
    return choice


def horizon_control(key: str, default: int = 2, label: str = "Forecast horizon") -> int:
    h = st.segmented_control(label, [1, 2, 3, 4], default=default, key=key,
                             format_func=lambda x: f"{x} week{'s' if x > 1 else ''} ahead")
    return h or default


def plot(fig):
    st.plotly_chart(fig, width="stretch", config=T.PLOT_CONFIG)


def footer():
    st.markdown('<div class="footer">Data: Epidemiology Unit, Ministry of Health, Sri Lanka, via '
                '<a href="https://github.com/thiyangt/denguedatahub">denguedatahub</a> (T. S. Talagala) · '
                'Weather: <a href="https://power.larc.nasa.gov/">NASA POWER</a> · '
                'A portfolio project, not an official public-health tool.</div>', unsafe_allow_html=True)


__all__ = ["bundle", "DataError", "page_header", "card", "kpis", "badge", "info", "warn", "staleness_notice",
           "risk_rows", "district_select", "horizon_control", "plot", "footer"]
