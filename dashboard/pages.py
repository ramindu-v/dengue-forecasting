"""The dashboard's pages. Each function renders one page; app.py wires them into the navigation."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import charts as C
from . import data as D
from . import theme as T
from . import ui

HEADLINE_H = 2      # the default outlook shown on summary pages


@st.cache_data(show_spinner=False)
def _lag_corr(hist: pd.DataFrame) -> pd.DataFrame:
    return D.rain_lag_correlation(hist)


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _alert_summary(tbl: pd.DataFrame, target: pd.Timestamp):
    high = tbl[tbl.alert == "High"].name.tolist()
    elev = tbl[tbl.alert == "Elevated"].name.tolist()
    if high:
        a = T.ALERT["High"]
        msg = (f"<b>{_plural(len(high), 'district')} on high alert</b> for the week of {target:%d %b %Y}: "
               f"{', '.join(high)}. The central forecast is at least 1.5× the usual upper level.")
        if elev:
            msg += f" A further {_plural(len(elev), 'district')} {'is' if len(elev) == 1 else 'are'} elevated."
    elif elev:
        a = T.ALERT["Elevated"]
        msg = (f"<b>{_plural(len(elev), 'district')} elevated</b> for the week of {target:%d %b %Y}; "
               "none on high alert.")
    else:
        a = T.ALERT["Normal"]
        msg = f"<b>All districts within their usual range</b> for the week of {target:%d %b %Y}."
    c = tbl.alert.value_counts()
    nums = "".join(f'<div style="--c:{T.ALERT[lv]["color"]}"><b>{int(c.get(lv, 0))}</b>'
                   f'<span>{T.ALERT[lv]["icon"]} {lv}</span></div>' for lv in ("High", "Elevated", "Normal"))
    st.markdown(f'<div class="cc-alert" style="--c:{a["color"]}"><div class="nums">{nums}</div>'
                f'<div class="msg" style="color:{a["text"]}">{msg}</div></div>', unsafe_allow_html=True)


# =========================================================================== Overview
def _pct(x: float) -> str:
    """Whole-percent label rounding halves up (24.5 -> 25), unlike Python's round-half-to-even."""
    return str(int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


def overview():
    """Homepage: command-centre layout (status line, large district map, situation readouts, timeline)."""
    b = ui.bundle()
    m = b.metrics
    nat = b.national.sort_values("week_start")
    last, prev = nat.iloc[-1], nat.iloc[-2]
    n_dist = int(m["data"]["districts"])
    gains = m["improvement_vs_naive_pct"]
    t0, t1 = m["test_years"][0], m["test_years"][-1]

    st.session_state["_cc_section"] = 0
    ui.status_line(b)

    left, right = st.columns([1.62, 1], gap="large")
    with left:
        st.markdown('<div class="cc-eyebrow">Outbreak intelligence · weekly</div>'
                    '<div class="cc-title">Sri Lanka dengue<br><em>outbreak intelligence</em></div>'
                    f'<p class="cc-lede">Reported cases and a 1–4 week forecast for every health district, '
                    f'with an alert when a district is heading above its usual level for the season. '
                    f'Backtested on {t0}–{t1}: {_pct(min(gains.values()))}–{_pct(max(gains.values()))}% lower error '
                    f'than assuming next week equals this week.</p>', unsafe_allow_html=True)
        h = ui.horizon_control("home_h", HEADLINE_H, label="Outlook horizon (weeks after the latest data)", short=True)
        tbl = D.risk_table(b.fc, b.coords, h)
        target = tbl.target_week.iloc[0]
        counts = tbl.alert.value_counts()
        n_high, n_elev = int(counts.get("High", 0)), int(counts.get("Elevated", 0))
        with st.container(key="cc_map"):
            st.markdown(f'<div class="cc-mapbar"><span><b class="ix">01</b> District threat map</span>'
                        f'<span>Outlook · week of <b>{target:%d %b %Y}</b> · +{h} wk</span></div>',
                        unsafe_allow_html=True)
            ui.plot(C.command_map(tbl, height=680))
            legend = "".join(
                f'<span><i style="background:{T.ALERT[lv]["color"]}"></i>{T.ALERT[lv]["icon"]} {lv} '
                f'<b>{int(counts.get(lv, 0))}</b></span>'
                for lv in ("High", "Elevated", "Normal"))
            st.markdown(f'<div class="cc-mapfoot"><div class="cc-legend">{legend}</div>'
                        f'<div class="k">Marker area = forecast cases · names show the central forecast · '
                        f'High = central forecast at least 1.5× the usual upper level</div></div>',
                        unsafe_allow_html=True)

    with right, st.container(key="cc_side"):
        wow = (last.cases / prev.cases - 1) * 100 if prev.cases else 0
        yr = last.week_start.year
        ytd = nat[nat.week_start.dt.year == yr].cases.sum()
        recent = nat.tail(26)
        st.markdown(
            f'<div class="cc-side"><div class="cc-sec"><span class="ix">02</span><b>Situation</b>'
            f'<span class="r">+{h} wk outlook</span></div>'
            f'<div class="cc-big"><span class="num" style="color:{T.ALERT["High"]["color"]}">{n_high}</span>'
            f'<span class="txt">of {n_dist} districts on<br>high alert<small>week of {target:%d %b %Y} · '
            f'{n_elev} more elevated</small></span></div>'
            f'{ui.alert_strip(tbl)}'
            f'<div class="cc-trend"><div class="l"><span>National · 26 wks</span>'
            f'<span>--- usual upper</span></div>{ui.sparkline(recent.cases, recent.upper)}</div>'
            f'<div class="cc-reads">'
            f'<div class="cc-read"><div class="l">Reported · {last.week_start:%d %b}</div>'
            f'<div class="v">{last.cases:,.0f}</div><div class="d">{wow:+.0f}% on previous week</div></div>'
            f'<div class="cc-read"><div class="l">vs usual upper level</div>'
            f'<div class="v" style="color:{T.ALERT["High"]["text"] if last.cases > last.upper else T.INK}">'
            f'{last.cases / last.upper:.1f}×</div><div class="d">usual upper {last.upper:,.0f}</div></div>'
            f'<div class="cc-read"><div class="l">{yr} to date</div><div class="v">{ytd:,.0f}</div>'
            f'<div class="d">reported cases, {nat[nat.week_start.dt.year == yr].shape[0]} weeks</div></div>'
            f'<div class="cc-read"><div class="l">{yr} peak week</div>'
            f'<div class="v">{nat[nat.week_start.dt.year == yr].cases.max():,.0f}</div>'
            f'<div class="d">week of {nat.loc[nat[nat.week_start.dt.year == yr].cases.idxmax()].week_start:%d %b}</div></div>'
            f'</div>'
            f'<div class="cc-sec"><span class="ix">03</span><b>Threat board</b><span class="r">forecast</span></div>'
            f'{ui.threat_rows(tbl.head(8), counts=counts)}'
            f'<div class="cc-more">Right number = central forecast; small = ratio to usual upper level and 80% range. '
            f'Bar ticks at 1× and 1.5× (High). {len(tbl) - 8} more districts on the risk page.</div>'
            f'</div>', unsafe_allow_html=True)
        if "risk" in PAGE_OBJECTS:
            st.page_link(PAGE_OBJECTS["risk"], label="Open the full risk view →")

    # ---- outbreak timeline
    st.markdown('<div class="cc-gap"></div><div class="cc-sec"><span class="ix">04</span><b>Outbreak timeline</b>'
                '<span class="s">National weekly cases against the usual range for the season (median–75th pct of the same '
                'weeks in the previous 5 years)</span></div>', unsafe_allow_html=True)
    since = b.latest - pd.DateOffset(years=3)
    hist = b.hist[b.hist.week_start > since]
    above = (hist.assign(a=hist.upper.notna() & (hist.cases > hist.upper))
             .groupby("week_start").a.sum().rename("n").reset_index())
    outlook = b.fc.groupby("target_week", as_index=False).point.sum()
    ui.plot(C.outbreak_timeline(nat[nat.week_start > since], above, outlook, b.latest, n_dist, height=470))
    st.markdown('<div class="note">Lower strip: how many districts reported more cases than their usual upper level '
                'that week. Dashed line: the sum of the district central forecasts (no range is shown, because '
                'district ranges do not add up to a national range).</div>', unsafe_allow_html=True)

    # ---- model readouts
    live = m.get("live_check", {})
    lg = live.get("improvement_vs_naive_pct", {})
    al = m["alerts"][f"h{HEADLINE_H}"]
    cells = [
        ("Backtest error vs naive", f"−{_pct(min(gains.values()))} to −{_pct(max(gains.values()))}%",
         f"MAE, 1–4 weeks ahead, {t0}–{t1}", True),
        ("80% ranges, coverage", f"{m['interval_coverage_80'] * 100:.1f}%",
         f"calibrated on 2019–2021 (raw {m['interval_coverage_80_raw'] * 100:.1f}%)", False),
        (f"Alert F1 · {HEADLINE_H} wks ahead", f"{al['model']['f1']:.2f}",
         f"naive {al['naive']['f1']:.2f} · recall {al['model']['recall']:.2f}", False),
    ]
    if lg:
        cells.append((f"{live.get('year', '')} out-of-sample", f"−{_pct(min(lg.values()))} to −{_pct(max(lg.values()))}%",
                      f"error vs naive, first {live.get('weeks', '')} weeks", True))
    st.markdown('<div class="cc-gap"></div><div class="cc-sec"><span class="ix">05</span><b>Model readout</b>'
                '<span class="s">LightGBM, one global model per horizon</span></div><div class="cc-strip">' +
                "".join(f'<div><div class="l">{l}</div><div class="v{" t" if t else ""}">{v}</div>'
                        f'<div class="d">{d}</div></div>' for l, v, d, t in cells) + "</div>",
                unsafe_allow_html=True)
    if "performance" in PAGE_OBJECTS:
        st.page_link(PAGE_OBJECTS["performance"], label="How the model was tested →")


# =========================================================================== National
def national():
    b = ui.bundle()
    ui.page_header("National situation", "Sri Lanka: weekly dengue cases",
                   "All 26 health districts combined. The shaded band is the national endemic channel: the "
                   "usual range for that time of year over the previous five years.")
    ui.staleness_notice(b)
    nat = b.national.sort_values("week_start")
    last = nat.iloc[-1]
    yr = last.week_start.year
    this_year = nat[nat.week_start.dt.year == yr]
    same = nat[(nat.week_start.dt.year == yr - 1) &
               (nat.week_start.dt.day_of_year <= last.week_start.day_of_year)].cases.sum()
    peak = this_year.nlargest(1, "cases").iloc[0]
    years = nat.assign(y=nat.week_start.dt.year).groupby("y").cases.sum()
    ui.kpis([
        {"label": f"Week of {last.week_start:%d %b %Y}", "value": f"{last.cases:,.0f}",
         "sub": f"{last.cases / last.upper:.1f}× the usual upper level" if last.upper else "", "color": T.INK_2},
        {"label": f"{yr} so far", "value": f"{this_year.cases.sum():,.0f}",
         "sub": f"{(this_year.cases.sum() / same - 1) * 100:+.0f}% vs the same weeks of {yr - 1}" if same else "",
         "color": T.ACCENT},
        {"label": f"{yr} peak week", "value": f"{peak.cases:,.0f}", "sub": f"week of {peak.week_start:%d %b}",
         "color": T.ALERT["High"]["color"]},
        {"label": "Record year", "value": f"{years.idxmax()}", "sub": f"{years.max():,.0f} reported cases",
         "color": T.INK_3},
    ])
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        with c1:
            ui.card("Weekly cases and the national endemic channel")
        span = c2.select_slider("Period", options=[2, 5, 10, 20], value=5, label_visibility="collapsed",
                                format_func=lambda y: f"last {y} years")
        ui.plot(C.national_trend(nat[nat.week_start > b.latest - pd.DateOffset(years=span)], height=420))

    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card("Cases per year", "Grey bar = year not yet complete")
        ui.plot(C.annual_totals(nat, height=330))
    with c2, st.container(border=True):
        weeks = 8
        recent = b.hist[b.hist.week_start > b.latest - pd.Timedelta(weeks=weeks)]
        share = (recent.groupby("district").cases.sum() / recent.cases.sum()).sort_values().tail(10)
        ui.card(f"Where the cases are: last {weeks} weeks", "Share of national cases, top 10 districts")
        fig = go.Figure(go.Bar(x=share.values, y=[D.display(d) for d in share.index], orientation="h",
                               marker=dict(color=T.ACCENT, cornerradius=3),
                               hovertemplate="%{y}: %{x:.1%} of cases<extra></extra>"))
        T.style(fig, 330, legend=False)
        fig.update_xaxes(tickformat=".0%", showgrid=True, gridcolor=T.GRID)
        fig.update_yaxes(showgrid=False)
        ui.plot(fig)


# =========================================================================== District
def district():
    b = ui.bundle()
    ui.page_header("District analysis", "One district in detail",
                   "Reported cases against the district's usual seasonal range, the 1–4 week forecast with its "
                   "80% range, rainfall, and how well the model has done here.")
    ui.staleness_notice(b)
    c1, c2 = st.columns(2)
    with c1:
        d = ui.district_select(b, key="district_page")
    years = c2.select_slider("History shown", options=[1, 2, 3, 5, 10], value=2,
                             format_func=lambda y: f"{y} year{'s' if y > 1 else ''}")
    name = D.display(d)
    fd = b.fc[b.fc.district == d].sort_values("target_week")
    hd = b.hist[(b.hist.district == d) & (b.hist.week_start > b.latest - pd.DateOffset(years=years))]
    h2 = fd[fd.horizon == HEADLINE_H].iloc[0]
    last_cases = float(h2.cases_latest)
    change = (h2.point / last_cases - 1) * 100 if last_cases else float("nan")
    a = T.ALERT[h2.alert]
    now_upper = hd.upper.iloc[-1] if len(hd) else float("nan")
    ui.kpis([
        {"label": f"Reported, week of {b.latest:%d %b %Y}", "value": f"{last_cases:,.0f}", "color": T.INK_2,
         "sub": f"usual upper level {now_upper:,.0f}" if pd.notna(now_upper) else "no usual level yet"},
        {"label": f"Forecast, week of {h2.target_week:%d %b}", "value": f"{h2.point:,.0f}", "color": T.ACCENT,
         "sub": (f"{change:+.0f}% · " if pd.notna(change) else "") + f"80% range {h2.low:,.0f}–{h2.high:,.0f}"},
        {"label": "Usual upper level, target week", "value": f"{h2.upper:,.0f}" if pd.notna(h2.upper) else "n/a",
         "sub": f"usual level {h2.typical:,.0f}" if pd.notna(h2.typical) else "", "color": T.CHANNEL},
        {"label": f"Alert, {HEADLINE_H} weeks ahead", "value": f"{a['icon']} {h2.alert}", "color": a["color"],
         "sub": "endemic channel"},
    ])
    with st.container(border=True):
        ui.card(f"{name}: reported cases, usual range and forecast",
                "Hover for values. Dotted line = usual upper level (the alert line).")
        ui.plot(C.history_forecast(hd, fd, b.latest, last_cases))
        tbl = pd.DataFrame({"Weeks ahead": fd.horizon, "Week of": fd.target_week.dt.strftime("%d %b %Y"),
                            "Forecast": fd.point.round(0), "80% low": fd.low.round(0), "80% high": fd.high.round(0),
                            "Usual upper": fd.upper.round(0),
                            "Alert": fd.alert.map(lambda x: f"{T.ALERT[x]['icon']} {x}")})
        st.dataframe(tbl, hide_index=True, width="stretch")

    c1, c2 = st.columns([1.5, 1], gap="medium")
    with c1, st.container(border=True):
        ui.card("Rainfall and cases", "Two panels on one time axis; rain usually leads cases by several weeks")
        if b.has_weather and hd.rain_mm.notna().any():
            ui.plot(C.rain_and_cases(hd, height=380))
        else:
            ui.info("No weather data available for this period.")
    with c2, st.container(border=True):
        ui.card("Model accuracy here", f"Backtest {b.metrics['test_years'][0]}–{b.metrics['test_years'][-1]}, "
                                       "mean absolute error in cases per week")
        dm = b.dm[b.dm.district == d].sort_values("horizon")
        st.dataframe(pd.DataFrame({"Weeks ahead": dm.horizon, "Model": dm.model.round(1), "Naive": dm.naive.round(1),
                                   "Lower error": dm.gain_pct.map(lambda g: f"{g:+.0f}%")}),
                     hide_index=True, width="stretch")
        st.markdown(f'<div class="note">Average {dm.mean_cases.mean():,.0f} reported cases per week in the test '
                    'years. Positive = the model beat "same as this week".</div>', unsafe_allow_html=True)


# =========================================================================== Trends
def trends():
    b = ui.bundle()
    ui.page_header("Historical trends", "Two decades of dengue in Sri Lanka",
                   "How cases are spread across districts, years and seasons. Dengue has two peaks a year, "
                   "following the south-west (May–Sep) and north-east (Dec–Feb) monsoons.")
    with st.container(border=True):
        ui.card("Cases per district per year", "Colour on a log scale so small districts stay visible; "
                                               "hover for exact totals. Complete years only.")
        ui.plot(C.year_heatmap(D.year_district_totals(b.hist)))
    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card("Seasonal pattern", "Share of each year's national cases falling in each month")
        ui.plot(C.seasonality(D.seasonal_profile(b.national)))
    with c2, st.container(border=True):
        ui.card("Cases per year", "National total; grey bar = year not yet complete")
        ui.plot(C.annual_totals(b.national, height=320))


# =========================================================================== Forecasts
def forecasts():
    b = ui.bundle()
    ui.page_header("Forecasts", "1–4 week forecasts for every district",
                   "Point forecast, calibrated 80% range and the usual upper level of the target week. "
                   "Ranges were widened using 2019–2021 so that about 80% of outcomes fall inside them.")
    ui.staleness_notice(b)
    h = ui.horizon_control("fc_h", HEADLINE_H)
    tbl = D.risk_table(b.fc, b.coords, h)
    tot = b.fc.groupby("horizon")[["point", "low", "high"]].sum()
    ui.kpis([{"label": f"{hh} week{'s' if hh > 1 else ''} ahead · all districts",
              "value": f"{tot.loc[hh, 'point']:,.0f}", "color": T.ACCENT if hh == h else T.AXIS,
              "sub": f"week of {b.fc[b.fc.horizon == hh].target_week.iloc[0]:%d %b} · sum of district forecasts"}
             for hh in (1, 2, 3, 4)])
    c1, c2 = st.columns([1.2, 1], gap="medium")
    with c1, st.container(border=True):
        ui.card(f"Forecast ranges, week of {tbl.target_week.iloc[0]:%d %b %Y}",
                "Dot = forecast, coloured by alert level · bar = 80% range · tick = usual upper level")
        ui.plot(C.forecast_ranges(tbl))
    with c2, st.container(border=True):
        ui.card("Forecast table", "Click a column to sort; the download includes every horizon")
        show = pd.DataFrame({"District": tbl.name, "Latest": tbl.cases_latest.round(0), "Forecast": tbl.point.round(0),
                             "Low": tbl.low.round(0), "High": tbl.high.round(0), "Usual upper": tbl.upper.round(0),
                             "Alert": tbl.alert.map(lambda x: f"{T.ALERT[x]['icon']} {x}")})
        st.dataframe(show, hide_index=True, width="stretch", height=26 * 35 + 40)
        out = b.fc.assign(district=b.fc.district.map(D.display))
        st.download_button("Download all forecasts (CSV)", out.to_csv(index=False).encode(),
                           f"dengue_forecast_{b.latest:%Y-%m-%d}.csv", "text/csv")


# =========================================================================== Outbreak risk
def risk():
    b = ui.bundle()
    ui.page_header("Outbreak risk", "Where cases are heading above normal",
                   "Alerts compare each forecast with the district's endemic channel for the target week.")
    ui.staleness_notice(b)
    h = ui.horizon_control("risk_h", HEADLINE_H)
    tbl = D.risk_table(b.fc, b.coords, h)
    _alert_summary(tbl, tbl.target_week.iloc[0])
    c1, c2 = st.columns([1.6, 1], gap="large")
    with c1, st.container(border=True):
        ui.card("District threat map", "Marker area = forecast cases · colour and symbol = alert level · "
                            "high-alert districts named with their central forecast. Drag to pan, double-click to zoom.")
        with st.container(key="cc_map"):
            st.markdown(f'<div class="cc-mapbar"><span><b class="ix">MAP</b> {len(tbl)} districts</span>'
                        f'<span>Week of <b>{tbl.target_week.iloc[0]:%d %b %Y}</b> · +{h} wk</span></div>',
                        unsafe_allow_html=True)
            ui.plot(C.command_map(tbl, height=660))
    with c2, st.container(border=True):
        ui.card("Threat board · all districts", "Sorted by alert level, then forecast size · "
                "small = ratio to usual upper level and 80% range · bar ticks at 1× and 1.5× (High)")
        st.markdown(ui.alert_strip(tbl) + ui.threat_rows(tbl, scroll=True), unsafe_allow_html=True)

    al = b.metrics["alerts"][f"h{h}"]
    with st.expander("How the alerts work, and how reliable they were"):
        st.markdown(
            "- **Usual level / upper level** come from the epidemiological *endemic channel*: the median and 75th "
            "percentile of the same 5-week window in each of the previous 5 years.\n"
            "- **Elevated:** the forecast, nudged towards the top of its 80% range, is above the upper level. "
            f"The nudge (a = {b.metrics['alert_threshold_a'][str(h)]}) was chosen on 2019–2021, never on the test "
            "years.\n"
            "- **High:** the central forecast is at least 1.5× the upper level (and at least 10 cases above it).\n"
            f"- **Backtest {b.metrics['test_years'][0]}–{b.metrics['test_years'][-1]}, {h} weeks ahead:** "
            f"alerts caught {al['model']['recall']:.0%} of real rises above the upper level "
            f"(naive: {al['naive']['recall']:.0%}), and {al['model']['precision']:.0%} of alerts were right. "
            + (f"When the model said **High**, cases really were above the upper level "
               f"{al['high']['share_above_upper']:.0%} of the time ({al['high']['n']} alerts)."
               if al["high"].get("n") else ""))


# =========================================================================== Weather & climate
def climate():
    b = ui.bundle()
    ui.page_header("Weather & climate", "Rainfall and dengue",
                   "Rain creates breeding sites for <i>Aedes</i> mosquitoes; infections follow weeks later. "
                   "Weather comes from NASA POWER, one point per district.")
    if not b.has_weather:
        ui.info("Weather data is not available in this build (run <code>fetch_weather.py</code> and "
                "<code>train.py</code>).")
        return
    m = b.metrics
    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card("How long after rain do cases rise?",
                "Correlation between weekly rain and cases N weeks later, after removing each district's usual "
                "seasonal pattern from both. All districts pooled; descriptive, not causal.")
        ui.plot(C.lag_correlation(_lag_corr(b.hist)))
    with c2, st.container(border=True):
        ui.card("Does weather improve the forecasts?", "Backtest MAE with and without the weather features")
        if "mae_without_weather" in m:
            rows = []
            for h in (1, 2, 3, 4):
                w, nw = m["mae_by_horizon"][str(h)]["point"], m["mae_without_weather"][str(h)]
                rows.append({"Weeks ahead": h, "Without weather": nw, "With weather": w,
                             "Gain": f"{(1 - w / nw) * 100:.1f}%"})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.markdown('<div class="note">Little or no gain one week ahead, a few percent at 3–4 weeks: rain → '
                        'breeding → infection → reporting takes weeks, so weather only helps further ahead.</div>',
                        unsafe_allow_html=True)
        else:
            ui.info("The with/without-weather comparison was skipped in this training run (<code>--fast</code>).")
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        with c1:
            d = ui.district_select(b, key="district_climate")
        years = c2.select_slider("Period", options=[1, 2, 3, 5], value=3, key="climate_years",
                                 format_func=lambda y: f"{y} yr")
        hd = b.hist[(b.hist.district == d) & (b.hist.week_start > b.latest - pd.DateOffset(years=years))]
        ui.card(f"{D.display(d)}: weekly cases and rainfall")
        ui.plot(C.rain_and_cases(hd, height=420))
    full = b.hist[b.hist.district == d]
    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card(f"{D.display(d)}: typical rainfall by month", "Average over all years")
        ui.plot(C.monthly_rain(full))
    with c2, st.container(border=True):
        ui.card(f"{D.display(d)}: typical cases by month", "Share of each year's cases (median and middle 50%)")
        ui.plot(C.seasonality(D.seasonal_profile(full[["week_start", "cases"]]), height=300))


# =========================================================================== Model performance
def performance():
    b = ui.bundle()
    m = b.metrics
    ty = f"{m['test_years'][0]}–{m['test_years'][-1]}"
    ui.page_header("Model performance", f"Honest backtest, {ty}",
                   "Expanding window: for each test year the model is trained only on earlier data, then forecasts "
                   "every week of that year exactly as it would in real use. It is compared with simple baselines.")
    ui.kpis([{"label": f"{h} week{'s' if h > 1 else ''} ahead · MAE",
              "value": f"{m['mae_by_horizon'][str(h)]['point']:.1f}<small>cases</small>",
              "sub": f"{m['improvement_vs_naive_pct'][str(h)]:.1f}% lower than naive "
                     f"({m['mae_by_horizon'][str(h)]['naive']:.1f})", "good": True} for h in (1, 2, 3, 4)])

    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card("Error by horizon", "Mean absolute error, cases per district per week (lower is better)")
        mae = pd.DataFrame(m["mae_by_horizon"]).T
        mae.index = mae.index.astype(int)
        ui.plot(C.mae_grouped(mae, lambda h: f"{h} wk ahead"))
    with c2, st.container(border=True):
        ui.card("Error by test year", "All horizons together. The sudden 2023 surge is the hardest year.")
        ui.plot(C.mae_grouped(pd.DataFrame(m["mae_by_year"]).T, str))

    c1, c2 = st.columns([1, 1.2], gap="medium")
    with c1, st.container(border=True):
        ui.card("Gain over naive, by district", "Share by which the model's error is lower than naive")
        h = ui.horizon_control("perf_h", 4)
        ui.plot(C.district_gain(b.dm, h, height=600))
    with c2:
        with st.container(border=True):
            ui.card("Outbreak alerts", "Will a district go above its usual upper level? Model vs naive")
            rows = []
            for hh in (1, 2, 3, 4):
                a = m["alerts"][f"h{hh}"]
                rows.append({"Weeks ahead": hh, "Model F1": a["model"]["f1"], "Naive F1": a["naive"]["f1"],
                             "Model recall": a["model"]["recall"], "Naive recall": a["naive"]["recall"],
                             "Precision": a["model"]["precision"],
                             "High alerts right": a["high"].get("share_above_upper")})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                         column_config={c: st.column_config.NumberColumn(format="%.2f")
                                        for c in ["Model F1", "Naive F1", "Model recall", "Naive recall",
                                                  "Precision", "High alerts right"]})
            st.markdown('<div class="note"><b>Recall</b>: share of real rises flagged in advance. '
                        '<b>High alerts right</b>: share of "High" alerts where cases really exceeded the upper '
                        'level.</div>', unsafe_allow_html=True)
        with st.container(border=True):
            ui.card("Forecast vs reality", "Backtest forecasts for one district and year")
            k1, k2, k3 = st.columns(3)
            with k1:
                d2 = ui.district_select(b, key="district_perf")
            y2 = k2.selectbox("Test year", m["test_years"], index=1)
            h2 = k3.selectbox("Weeks ahead", [1, 2, 3, 4], index=3)
            bt = b.bt[(b.bt.district == d2) & (b.bt.test_year == y2) & (b.bt.horizon == h2)].sort_values("target_week")
            if bt.empty:
                ui.info("No backtest forecasts for this selection.")
            else:
                ui.plot(C.backtest_explorer(bt, height=320))

    if b.live is not None and "live_check" in m:
        lc = m["live_check"]
        with st.container(border=True):
            ui.card(f"Out-of-sample check: {lc['year']} so far",
                    f"Models trained only on data before {lc['year']}, forecasting {lc['weeks']} weeks of a year "
                    "with a very large epidemic. Reported separately; not part of the headline results.")
            c1, c2 = st.columns([1.6, 1])
            with c1:
                hl = ui.horizon_control("live_h", 2)
                ui.plot(C.live_national(b.live, hl, height=320))
            with c2:
                st.dataframe(pd.DataFrame([{"Weeks ahead": h, "Model MAE": lc["mae_by_horizon"][str(h)]["point"],
                                            "Naive MAE": lc["mae_by_horizon"][str(h)]["naive"],
                                            "Lower error": f"{lc['improvement_vs_naive_pct'][str(h)]:.1f}%"}
                                           for h in (1, 2, 3, 4)]), hide_index=True, width="stretch")
                st.markdown(f'<div class="note">Chart: national totals (sum of district forecasts). Calibrated 80% '
                            f'ranges covered {lc["interval_coverage_80"]:.0%} of district outcomes this year.</div>',
                            unsafe_allow_html=True)


# =========================================================================== Uncertainty & explanations
def uncertainty():
    b = ui.bundle()
    m = b.metrics
    ui.page_header("Uncertainty & explanations", "How far to trust the forecasts",
                   "Every forecast comes with an 80% range. Here: how often those ranges held, how they were "
                   "calibrated, and what the model relies on.")
    it = D.interval_table(b.bt)
    k = m["interval_scale_k"]
    ui.kpis([
        {"label": "Raw quantile ranges", "value": f"{m['interval_coverage_80_raw']:.0%}",
         "sub": "of outcomes inside (target 80%)", "color": T.BASELINE[0]},
        {"label": "Calibrated ranges", "value": f"{m['interval_coverage_80']:.0%}",
         "sub": "widened using 2019–2021 only", "good": True},
        {"label": "Widening factor (log scale)", "value": f"{k['1']}–{k['4']}×",
         "sub": "1 → 4 weeks ahead", "color": T.ACCENT},
        {"label": "Average error (bias), 4 wks", "value": f"{m['mean_error_by_horizon']['4']:+.1f}",
         "sub": "cases per district-week (slightly low)", "color": T.INK_3},
    ])
    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card("Coverage of the 80% range", f"Backtest {m['test_years'][0]}–{m['test_years'][-1]}, by horizon")
        ui.plot(C.coverage(it))
    with c2, st.container(border=True):
        ui.card("Coverage by test year", "Calibrated ranges. Surge years (2022–23) are harder to bracket.")
        cy = pd.DataFrame({"Year": list(m["coverage_by_year"]), "Coverage": list(m["coverage_by_year"].values())})
        st.dataframe(cy, hide_index=True, width="stretch",
                     column_config={"Coverage": st.column_config.ProgressColumn(format="percent", min_value=0,
                                                                                max_value=1)})
        st.dataframe(pd.DataFrame({"Weeks ahead": it.horizon, "Median width, raw": it.width_raw.round(1),
                                   "Median width, calibrated": it.width_cal.round(1)}),
                     hide_index=True, width="stretch")

    c1, c2 = st.columns([1.2, 1], gap="medium")
    with c1, st.container(border=True):
        ui.card("What the model relies on", "Share of total split gain in the point model")
        h = ui.horizon_control("imp_h", 4)
        ui.plot(C.importance(b.imp, h))
    with c2, st.container(border=True):
        ui.card("Reading the uncertainty")
        st.markdown(
            "- The model predicts the **change in log cases** from this week, so ranges are wider in absolute "
            "terms when cases are high.\n"
            "- The 10% and 90% **quantile models** were slightly over-confident, so their ranges are stretched "
            "around the forecast by the factor above, chosen on 2019–2021 (a split-conformal-style correction) "
            "and applied unchanged to the test years and live forecasts.\n"
            "- Point forecasts sit **a few cases low on average**: converting a log-scale forecast back gives a "
            "median-type forecast, which is what minimises absolute error.\n"
            "- **Sudden surges can't be foreseen before they start;** the model reacts within a week or two.\n"
            "- Reported cases are not infections: testing and reporting delays matter, especially in the most "
            "recent weeks.\n"
            "- Feature importance shows what the model uses, not what causes dengue.")


# =========================================================================== About
def about():
    b = ui.bundle()
    m = b.metrics
    ui.page_header("Methods & data", "How this works", "A portfolio project, not an official public-health tool.")
    c1, c2 = st.columns(2, gap="medium")
    with c1, st.container(border=True):
        ui.card("Data")
        st.markdown(
            f"- **Dengue cases:** weekly reported cases for 26 health districts, {m['data']['first_week']} to "
            f"{m['data']['last_week']} ({m['data']['rows']:,} district-weeks). Weekly Epidemiological Reports of the "
            "Epidemiology Unit, Ministry of Health, Sri Lanka, compiled in the "
            "[denguedatahub](https://github.com/thiyangt/denguedatahub) R package by Dr. Thiyanga S. Talagala.\n"
            "- **Weather:** daily rainfall (PRECTOTCORR), 2 m temperature (T2M) and relative humidity (RH2M) at one "
            "point per district from the [NASA POWER](https://power.larc.nasa.gov/) project (NASA Langley Research "
            "Center), aggregated to the reporting weeks.\n"
            "- **Kalmunai** is a regional health division reported separately from Ampara.\n"
            "- **Known gaps:** some long runs of zero-case weeks are probably missing reports (e.g. Monaragala, "
            "Aug 2019 – Dec 2020; northern districts 2006–2010; several districts Apr–Jul 2012). They are kept as "
            "reported; they fall in the training years, not the test years.")
        if not b.exclusions.empty:
            st.markdown("**Weeks excluded as reporting problems** (`data/quality_exclusions.csv`):")
            st.dataframe(b.exclusions.assign(week_start=b.exclusions.week_start.dt.strftime("%d %b %Y"))
                         .rename(columns={"week_start": "Week of", "reason": "Reason"}),
                         hide_index=True, width="stretch")
    with c2, st.container(border=True):
        ui.card("Method")
        st.markdown(
            "- **Direct multi-horizon forecasting:** one global LightGBM model per horizon (1–4 weeks), trained on "
            "all districts together so small districts borrow strength from large ones.\n"
            "- **Target:** change in log(1 + cases) from the latest week, so the trees can follow record epidemics.\n"
            "- **Features known at forecast time only:** last 8 weeks, rolling means, trend, same season last year, "
            "national level and trend, time of year, and rainfall, temperature and humidity 0–11 weeks earlier. "
            "A unit test checks that changing future data never changes the features.\n"
            "- **80% ranges:** 10% / 90% quantile models, calibrated on 2019–2021.\n"
            "- **Alerts:** the endemic channel (median and 75th percentile of the previous 5 years).\n"
            f"- **Evaluation:** expanding-window backtest {m['test_years'][0]}–{m['test_years'][-1]} against naive, "
            "4-week mean and seasonal-naive baselines; validation years 2019–2021 for every tuning choice.")


PAGES = {
    "Situation": [(overview, "Overview", ":material/dashboard:", "overview"),
                  (national, "National situation", ":material/public:", "national"),
                  (district, "District analysis", ":material/location_on:", "district"),
                  (trends, "Historical trends", ":material/calendar_month:", "trends")],
    "Outlook": [(forecasts, "Forecasts", ":material/trending_up:", "forecasts"),
                (risk, "Outbreak risk", ":material/crisis_alert:", "risk"),
                (climate, "Weather & climate", ":material/rainy:", "climate")],
    "Model": [(performance, "Model performance", ":material/speed:", "performance"),
              (uncertainty, "Uncertainty & explanations", ":material/insights:", "uncertainty"),
              (about, "Methods & data", ":material/info:", "about")],
}
PAGE_OBJECTS: dict = {}     # url_path -> st.Page, filled by app.py (used for in-page links)
