"""Small HTML building blocks and Streamlit helpers shared by the pages."""

from __future__ import annotations

from html import escape

import numpy as np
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


def status_line(b: Bundle):
    """Thin monospaced feed line shown at the top of every page; honest about how old the data is."""
    age = data_age_weeks(b.latest)
    stale = (f'<span class="cc-stale">▲ Feed <b>{age} weeks old</b>: the outlook shows what the model expected '
             f'then, not a current forecast</span>') if age >= 4 else f'<span>Feed age <b>{age} wk</b></span>'
    st.markdown(
        f'<div class="cc-status"><span><i class="cc-live"></i>Dengue surveillance · Sri Lanka · '
        f'<b>{b.fc.district.nunique()} health districts</b></span>'
        f'<span>Data to week of <b>{b.latest:%d %b %Y}</b></span>'
        f'<span>Outlook to <b>{b.fc.target_week.max():%d %b %Y}</b></span>{stale}</div>', unsafe_allow_html=True)


def page_header(eyebrow: str, title: str, text: str = ""):
    """Status line, then a mono eyebrow, a large title and a short lede. Resets the section numbering."""
    st.session_state["_cc_section"] = 0
    try:
        status_line(bundle())
    except DataError:
        pass
    st.markdown(f'<div class="page-head"><div class="cc-eyebrow">{eyebrow}</div><h1 class="cc-h1">{title}</h1>'
                + (f'<p class="cc-lede">{text}</p>' if text else "") + "</div>", unsafe_allow_html=True)


def card(title: str, sub: str | None = None):
    """Numbered section heading (hairline rule, mono index) in place of a card title."""
    n = st.session_state.get("_cc_section", 0) + 1
    st.session_state["_cc_section"] = n
    st.markdown(f'<div class="cc-sec"><span class="ix">{n:02d}</span><b>{title}</b></div>'
                + (f'<div class="cc-secsub">{sub}</div>' if sub else ""), unsafe_allow_html=True)


def kpis(items: list[dict]):
    """Readout strip. items: dicts with label, value, sub (optional), color (optional), good (bool)."""
    cells = []
    for it in items:
        style = f'style="--kc:{it["color"]}"' if it.get("color") else ""
        cls = "v t" if it.get("good") else "v"
        cells.append(f'<div {style}><div class="l">{it["label"]}</div>'
                     f'<div class="{cls}">{it["value"]}</div><div class="d">{it.get("sub", "")}</div></div>')
    st.markdown(f'<div class="cc-strip cc-kpis" style="--n:{len(items)}">' + "".join(cells) + "</div>",
                unsafe_allow_html=True)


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
    """Kept for the pages that call it. The data-age warning now lives in the status line at the top of
    every page (see status_line), so nothing extra is drawn here."""
    return None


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


def threat_rows(tbl: pd.DataFrame, scroll: bool = False, counts: pd.Series | None = None) -> str:
    """Ranked threat board grouped by alert level. Each row: rank, alert glyph (with label), name, ratio to the
    usual upper level with its 80% forecast range, a ratio bar on a 0-3x scale (ticks at 1x = usual upper level and
    1.5x = High threshold), and the central forecast. `counts` gives group totals when only the top rows are shown."""
    counts = tbl.alert.value_counts() if counts is None else counts
    rows, level = [], None
    for k, r in enumerate(tbl.itertuples(), start=1):
        a = T.ALERT[r.alert]
        if r.alert != level:
            level = r.alert
            rows.append(f'<div class="cc-grp" style="--c:{a["color"]}"><span>{a["icon"]} {r.alert}</span>'
                        f'<b>{int(counts.get(r.alert, 0))}</b><i></i></div>')
        ratio = r.ratio if pd.notna(r.ratio) else None
        width = min((ratio or 0) / 3, 1) * 100
        ratio_txt = f"{ratio:.1f}×" if ratio is not None else "n/a"
        rows.append(
            f'<div class="cc-row" title="{escape(r.name)}: {r.alert}, forecast {r.point:,.0f} '
            f'(80%: {r.low:,.0f}–{r.high:,.0f})">'
            f'<span class="k">{k:02d}</span>'
            f'<span class="g" style="color:{a["color"]}" aria-label="{r.alert}">{a["icon"]}</span>'
            f'<span class="n">{escape(r.name)}<small>{ratio_txt} usual · {r.low:,.0f}–{r.high:,.0f}</small></span>'
            f'<span class="bar"><span style="width:{width:.0f}%;background:{a["color"]}"></span>'
            f'<i style="left:33.3%"></i><i class="h" style="left:50%"></i></span>'
            f'<span class="v">{r.point:,.0f}</span></div>')
    return f'<div class="cc-board{" scroll" if scroll else ""}">' + "".join(rows) + "</div>"


def alert_strip(tbl: pd.DataFrame) -> str:
    """One cell per district in board order, coloured by alert level (hover shows the name), with counts below."""
    cells = "".join(f'<i style="background:{T.ALERT[a]["color"]}" title="{escape(n)}: {a}"></i>'
                    for n, a in zip(tbl.name, tbl.alert))
    c = tbl.alert.value_counts()
    keys = "".join(f'<span style="--c:{T.ALERT[lv]["color"]}">{T.ALERT[lv]["icon"]} {lv} <b>{int(c[lv])}</b></span>'
                   for lv in T.ALERT_ORDER if c.get(lv, 0))
    return f'<div class="cc-astrip" role="img" aria-label="Alert level of each district">{cells}</div>' \
           f'<div class="cc-akeys">{keys}</div>'


def sparkline(values: pd.Series, upper: pd.Series | None = None, w: int = 300, h: int = 44) -> str:
    """Inline SVG trend of real values (and, optionally, the usual upper level dashed). Last point marked."""
    v = values.astype(float).to_numpy()
    u = upper.astype(float).to_numpy() if upper is not None else None
    top = max(float(np.nanmax(v)), float(np.nanmax(u)) if u is not None else 0) * 1.08 or 1
    xs = np.linspace(2, w - 4, len(v))

    def pts(a):
        return " ".join(f"{x:.1f},{h - 3 - (y / top) * (h - 8):.1f}" for x, y in zip(xs, a) if not np.isnan(y))
    area = f"2,{h - 3} {pts(v)} {xs[-1]:.1f},{h - 3}"
    ly = h - 3 - (v[-1] / top) * (h - 8)
    up = (f'<polyline points="{pts(u)}" fill="none" stroke="{T.INK_3}" stroke-width="1" stroke-dasharray="3 3"/>'
          if u is not None else "")
    return (f'<svg class="cc-spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<polygon points="{area}" fill="rgba(45,212,191,.12)"/>{up}'
            f'<polyline points="{pts(v)}" fill="none" stroke="{T.ACCENT}" stroke-width="1.6" '
            f'vector-effect="non-scaling-stroke"/>'
            f'<circle cx="{xs[-1]:.1f}" cy="{ly:.1f}" r="2.6" fill="{T.ACCENT}"/></svg>')


def district_select(b: Bundle, key: str = "district", label: str = "District"):
    """District picker shared across pages (remembers the choice)."""
    options = b.districts
    if st.session_state.get("district_choice") not in options:
        st.session_state["district_choice"] = "Colombo" if "Colombo" in options else options[0]
    choice = st.selectbox(label, options, index=options.index(st.session_state["district_choice"]),
                          format_func=display, key=key)
    st.session_state["district_choice"] = choice
    return choice


def horizon_control(key: str, default: int = 2, label: str = "Forecast horizon", short: bool = False) -> int:
    fmt = (lambda x: f"+{x} wk") if short else (lambda x: f"{x} week{'s' if x > 1 else ''} ahead")
    h = st.segmented_control(label, [1, 2, 3, 4], default=default, key=key, format_func=fmt)
    return h or default


def plot(fig):
    st.plotly_chart(fig, width="stretch", config=T.PLOT_CONFIG)


def footer():
    st.markdown('<div class="footer">Data: Epidemiology Unit, Ministry of Health, Sri Lanka, via '
                '<a href="https://github.com/thiyangt/denguedatahub">denguedatahub</a> (T. S. Talagala) · '
                'Weather: <a href="https://power.larc.nasa.gov/">NASA POWER</a> · '
                'A portfolio project, not an official public-health tool.</div>', unsafe_allow_html=True)


__all__ = ["bundle", "DataError", "status_line", "page_header", "card", "kpis", "badge", "info", "warn", "staleness_notice",
           "risk_rows", "threat_rows", "alert_strip", "sparkline", "district_select", "horizon_control", "plot", "footer"]
