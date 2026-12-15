"""
Plotly figure builders. Each takes prepared data and returns a styled figure; no Streamlit here.

Conventions (see theme.py): the model is teal, reported cases are the primary ink, baselines are
greys, the endemic channel is a neutral band, alert levels use the status palette with labels.
One y-axis per chart: rainfall and cases are drawn as stacked panels, never on a dual axis.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import theme as T
from .data import FEATURE_NAMES, WEATHER_PREFIXES, display

HOVER_CASES = "%{y:,.0f} cases"


def _band(fig, x, lo, hi, fill, name, showlegend=True, row=None, col=None, legendgroup=None):
    kw = dict(row=row, col=col) if row else {}
    fig.add_trace(go.Scatter(x=x, y=hi, mode="lines", line=dict(width=0), hoverinfo="skip",
                             showlegend=False, legendgroup=legendgroup), **kw)
    fig.add_trace(go.Scatter(x=x, y=lo, mode="lines", line=dict(width=0), fill="tonexty", fillcolor=fill,
                             name=name, hoverinfo="skip", showlegend=showlegend, legendgroup=legendgroup), **kw)


def _data_end_marker(fig, latest):
    fig.add_vline(x=latest, line=dict(color=T.AXIS, width=1))
    fig.add_annotation(x=latest, y=1, yref="paper", text="latest data", showarrow=False, xanchor="right",
                       yanchor="bottom", xshift=-4, font=dict(color=T.INK_3, size=11))


# ----------------------------------------------------------------- time series

def history_forecast(hd: pd.DataFrame, fd: pd.DataFrame, latest: pd.Timestamp, last_cases: float,
                     height: int = 430) -> go.Figure:
    """Reported cases with the usual seasonal range, plus the 1-4 week forecast and its 80% range."""
    fig = go.Figure()
    _band(fig, hd.week_start, hd.typical, hd.upper, T.CHANNEL_SOFT, "Usual range (median–75th pct)")
    fig.add_trace(go.Scatter(x=hd.week_start, y=hd.upper, name="Usual upper level (alert line)",
                             line=dict(color=T.CHANNEL, width=1.2, dash="dot"),
                             hovertemplate="Upper level %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=hd.week_start, y=hd.cases, name="Reported cases",
                             line=dict(color=T.ACTUAL, width=2),
                             hovertemplate="Reported %{y:,.0f}<extra></extra>"))
    fx = pd.concat([pd.DataFrame({"target_week": [latest], "point": [last_cases],
                                  "low": [last_cases], "high": [last_cases]}),
                    fd[["target_week", "point", "low", "high"]]], ignore_index=True)
    _band(fig, fx.target_week, fx.low, fx.high, T.ACCENT_SOFT, "80% forecast range")
    fig.add_trace(go.Scatter(x=fx.target_week, y=fx.point, name="Forecast", mode="lines+markers",
                             line=dict(color=T.ACCENT, width=2.5), marker=dict(size=8, line=dict(width=2, color=T.SURFACE)),
                             customdata=np.c_[fx.low, fx.high],
                             hovertemplate="Forecast %{y:,.0f} (80%: %{customdata[0]:,.0f}–%{customdata[1]:,.0f})<extra></extra>"))
    _data_end_marker(fig, latest)
    T.style(fig, height)
    fig.update_layout(hovermode="x unified", yaxis_title="Cases per week")
    fig.update_yaxes(rangemode="tozero")
    return fig


def national_trend(nat: pd.DataFrame, height: int = 400) -> go.Figure:
    fig = go.Figure()
    _band(fig, nat.week_start, nat.typical, nat.upper, T.CHANNEL_SOFT, "Usual range")
    fig.add_trace(go.Scatter(x=nat.week_start, y=nat.upper, name="Usual upper level",
                             line=dict(color=T.CHANNEL, width=1.2, dash="dot"),
                             hovertemplate="Upper level %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=nat.week_start, y=nat.cases, name="Reported cases (all districts)",
                             line=dict(color=T.ACCENT, width=2), fill="tozeroy", fillcolor=T.ACCENT_SOFT_2,
                             hovertemplate="%{x|%d %b %Y}: %{y:,.0f} cases<extra></extra>"))
    T.style(fig, height)
    fig.update_layout(hovermode="x unified", yaxis_title="Cases per week")
    return fig


def annual_totals(nat: pd.DataFrame, height: int = 300) -> go.Figure:
    y = nat.assign(year=nat.week_start.dt.year).groupby("year").agg(cases=("cases", "sum"),
                                                                    weeks=("cases", "size")).reset_index()
    partial = y.weeks < 52
    colors = np.where(partial, T.BASELINE[2], T.ACCENT)
    fig = go.Figure(go.Bar(x=y.year, y=y.cases, marker=dict(color=colors, cornerradius=4),
                           customdata=y.weeks,
                           hovertemplate="%{x}: %{y:,.0f} cases (%{customdata} weeks reported)<extra></extra>"))
    peak = y.loc[y.cases.idxmax()]
    fig.add_annotation(x=peak.year, y=peak.cases, text=f"{peak.cases:,.0f}", showarrow=False, yshift=10,
                       font=dict(color=T.INK, size=11))
    T.style(fig, height, legend=False)
    fig.update_layout(bargap=0.25, yaxis_title="Cases per year")
    return fig


def rain_and_cases(hd: pd.DataFrame, height: int = 420) -> go.Figure:
    """Two aligned panels (shared time axis): weekly cases on top, weekly rainfall below."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.6, 0.4])
    fig.add_trace(go.Scatter(x=hd.week_start, y=hd.cases, name="Reported cases", line=dict(color=T.ACTUAL, width=2),
                             hovertemplate="%{y:,.0f} cases<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Bar(x=hd.week_start, y=hd.rain_mm, name="Weekly rainfall", marker=dict(color=T.RAIN),
                         hovertemplate="%{y:,.0f} mm rain<extra></extra>"), row=2, col=1)
    T.style(fig, height)
    fig.update_layout(hovermode="x unified", bargap=0.15)
    fig.update_yaxes(title_text="Cases / week", row=1, col=1)
    fig.update_yaxes(title_text="Rain (mm / week)", row=2, col=1)
    return fig


def backtest_explorer(b: pd.DataFrame, height: int = 340, show_range: bool = True) -> go.Figure:
    fig = go.Figure()
    if show_range:
        _band(fig, b.target_week, b.low, b.high, T.ACCENT_SOFT, "80% range (calibrated)")
    fig.add_trace(go.Scatter(x=b.target_week, y=b.naive, name="Naive (same as origin week)",
                             line=dict(color=T.BASELINE[0], width=1.5, dash="dot"),
                             hovertemplate="Naive %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=b.target_week, y=b.target_cases, name="Reported",
                             line=dict(color=T.ACTUAL, width=2), hovertemplate="Reported %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=b.target_week, y=b.point, name="Forecast",
                             line=dict(color=T.ACCENT, width=2.2), hovertemplate="Forecast %{y:,.0f}<extra></extra>"))
    T.style(fig, height)
    fig.update_layout(hovermode="x unified", yaxis_title="Cases per week")
    return fig


def live_national(live: pd.DataFrame, horizon: int, height: int = 340) -> go.Figure:
    # No range band: adding up district quantiles does not give a valid range for the national total
    g = (live[live.horizon == horizon].groupby("target_week")
         [["target_cases", "point", "naive"]].sum().reset_index())
    return backtest_explorer(g, height, show_range=False)


# ----------------------------------------------------------------- map & risk

MAP_ZOOM = 6.25


def risk_map(tbl: pd.DataFrame, height: int = 600) -> go.Figure:
    fig = go.Figure()
    size = 9 + 34 * np.sqrt(tbl.point.clip(lower=0) / max(tbl.point.max(), 1))
    for level in T.ALERT_ORDER:
        m = tbl.alert == level
        if not m.any():
            continue
        a = T.ALERT[level]
        d = tbl[m]
        fig.add_trace(go.Scattermap(
            lat=d.lat, lon=d.lon, mode="markers", name=f"{a['icon']} {level}",
            marker=dict(size=size[m], color=a["color"], opacity=0.82),
            customdata=np.c_[d.name, d.point, d.low, d.high, d.upper, d.cases_latest, d.ratio],
            hovertemplate=("<b>%{customdata[0]}</b> · " + level +
                           "<br>Forecast %{customdata[1]:,.0f} (80%: %{customdata[2]:,.0f}–%{customdata[3]:,.0f})"
                           "<br>Usual upper level %{customdata[4]:,.0f} · %{customdata[6]:.1f}×"
                           "<br>Latest week %{customdata[5]:,.0f}<extra></extra>")))
    labels = tbl.nlargest(8, "point")
    # Shift each name east by its bubble radius so it isn't covered (web-mercator degrees per pixel at MAP_ZOOM)
    shift = (size[labels.index] / 2 + 2) * 360 / (512 * 2 ** MAP_ZOOM)  # MapLibre uses 512-px tiles
    fig.add_trace(go.Scattermap(lat=labels.lat, lon=labels.lon + shift, mode="markers+text", text=labels.name,
                                marker=dict(size=1, opacity=0), textposition="middle right",
                                textfont=dict(color=T.INK, size=11), hoverinfo="skip", showlegend=False))
    fig.update_layout(
        map=dict(style="carto-darkmatter-nolabels", center=dict(lat=7.85, lon=80.7), zoom=MAP_ZOOM),
        height=height, margin=dict(l=0, r=0, t=0, b=0),
        legend=dict(orientation="h", x=0.02, y=0.98, yanchor="top", bgcolor="rgba(11,19,36,0.88)",
                    bordercolor=T.LINE, borderwidth=1, font=dict(color=T.INK, size=12)))
    return fig


def forecast_ranges(tbl: pd.DataFrame, height: int | None = None) -> go.Figure:
    """Dot-and-range chart: every district's forecast with its 80% range and usual upper level."""
    d = tbl.sort_values("point")
    fig = go.Figure()
    # log axis: show at least 0.5 so districts forecasting ~0 cases still get a visible range
    lo, hi = d.low.clip(lower=0.5), d.high.clip(lower=0.5)
    fig.add_trace(go.Scatter(
        x=np.r_[lo, hi], y=np.r_[d.name, d.name], mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(size=0.1, color="rgba(0,0,0,0)")))
    for r, l, h in zip(d.itertuples(), lo, hi):
        fig.add_shape(type="line", x0=l, x1=h, y0=r.name, y1=r.name,
                      line=dict(color="rgba(45,212,191,0.55)", width=6))
    fig.add_trace(go.Scatter(x=d.upper.clip(lower=0.5), y=d.name, mode="markers", name="Usual upper level",
                             marker=dict(symbol="line-ns", size=14, line=dict(color=T.INK_2, width=2)),
                             customdata=d.upper, hovertemplate="Upper level %{customdata:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=d.point.clip(lower=0.5), y=d.name, mode="markers", name="Forecast (bar = 80% range)",
                             marker=dict(size=9, color=[T.ALERT[a]["color"] for a in d.alert],
                                         line=dict(color=T.SURFACE, width=2)),
                             customdata=np.c_[d.low, d.high, d.alert, d.point],
                             hovertemplate="%{y}: %{customdata[3]:,.0f} (80%: %{customdata[0]:,.0f}–%{customdata[1]:,.0f}) · %{customdata[2]}<extra></extra>"))
    T.style(fig, height or 26 * len(d) + 80)
    fig.update_xaxes(title_text="Cases in the target week (log scale)", type="log", gridcolor=T.GRID,
                     showgrid=True)
    fig.update_yaxes(showgrid=False)
    return fig


# ----------------------------------------------------------------- historical patterns

def year_heatmap(totals: pd.DataFrame, height: int = 640) -> go.Figure:
    t = totals.copy()
    t.index = t.index.map(display)
    t = t.loc[t.sum(axis=1).sort_values().index]
    z = np.log10(t.clip(lower=1))
    ticks = [10, 100, 1_000, 10_000, 30_000]
    fig = go.Figure(go.Heatmap(
        z=z.values, x=[str(c) for c in t.columns], y=t.index, customdata=t.values,
        colorscale=[[i / (len(T.TEAL_RAMP) - 1), c] for i, c in enumerate(T.TEAL_RAMP)],
        xgap=2, ygap=2, hovertemplate="%{y}, %{x}: %{customdata:,.0f} cases<extra></extra>",
        colorbar=dict(title=dict(text="Cases / yr", font=dict(color=T.INK_2)), tickvals=np.log10(ticks),
                      ticktext=[f"{v:,}" for v in ticks], tickfont=dict(color=T.INK_2), outlinewidth=0,
                      thickness=10)))
    T.style(fig, height, legend=False)
    fig.update_xaxes(showline=False, ticks="", tickangle=0, nticks=8)
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    return fig


def seasonality(profile: pd.DataFrame, height: int = 320) -> go.Figure:
    q = profile.groupby("month").share.describe(percentiles=[0.25, 0.5, 0.75]).reset_index()
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    x = [months[m - 1] for m in q.month]
    fig = go.Figure()
    _band(fig, x, q["25%"], q["75%"], T.ACCENT_SOFT, "Middle 50% of years")
    fig.add_trace(go.Scatter(x=x, y=q["50%"], name="Median year", mode="lines+markers",
                             line=dict(color=T.ACCENT, width=2.5), marker=dict(size=8),
                             hovertemplate="%{x}: %{y:.1%} of the year's cases<extra></extra>"))
    T.style(fig, height)
    fig.update_yaxes(tickformat=".0%", title_text="Share of annual cases", rangemode="tozero")
    return fig


def monthly_rain(hd: pd.DataFrame, height: int = 300) -> go.Figure:
    m = (hd.assign(month=hd.week_start.dt.month).groupby("month").rain_mm.mean() * 52 / 12).reset_index()
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    fig = go.Figure(go.Bar(x=[months[i - 1] for i in m.month], y=m.rain_mm, marker=dict(color=T.RAIN, cornerradius=4),
                           hovertemplate="%{x}: about %{y:,.0f} mm<extra></extra>"))
    T.style(fig, height, legend=False)
    fig.update_layout(bargap=0.3, yaxis_title="Typical rain (mm / month)")
    return fig


def lag_correlation(lc: pd.DataFrame, height: int = 300) -> go.Figure:
    best = lc.loc[lc.r.idxmax()]
    colors = [T.RAIN if lag != best.lag else T.ACCENT for lag in lc.lag]
    fig = go.Figure(go.Bar(x=lc.lag, y=lc.r, marker=dict(color=colors, cornerradius=4),
                           hovertemplate="Rain %{x} weeks earlier: r = %{y:.3f}<extra></extra>"))
    fig.add_annotation(x=best.lag, y=best.r, text=f"peak: {int(best.lag)} weeks", showarrow=False, yshift=12,
                       font=dict(color=T.INK, size=11))
    T.style(fig, height, legend=False)
    fig.update_layout(bargap=0.25, xaxis_title="Weeks between rainfall and cases", yaxis_title="Correlation (r)")
    fig.update_xaxes(dtick=2)
    return fig


# ----------------------------------------------------------------- model performance

METHOD_NAMES = {"point": "LightGBM model", "naive": "Same as this week (naive)",
                "mean4": "Average of last 4 weeks", "seasonal_naive": "Same week last year"}
METHOD_COLORS = {"LightGBM model": T.ACCENT, "Same as this week (naive)": T.BASELINE[0],
                 "Average of last 4 weeks": T.BASELINE[1], "Same week last year": T.BASELINE[2]}


def mae_grouped(mae: pd.DataFrame, xlabel, height: int = 360) -> go.Figure:
    """mae: index = groups (horizon or year), columns = methods."""
    fig = go.Figure()
    for col, name in METHOD_NAMES.items():
        if col not in mae:
            continue
        fig.add_trace(go.Bar(x=[xlabel(i) for i in mae.index], y=mae[col], name=name,
                             marker=dict(color=METHOD_COLORS[name], cornerradius=4),
                             hovertemplate=name + ": %{y:.2f}<extra>%{x}</extra>"))
    T.style(fig, height)
    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.08, yaxis_title="Mean absolute error (cases)")
    return fig


def district_gain(dm: pd.DataFrame, horizon: int, height: int = 640) -> go.Figure:
    d = dm[dm.horizon == horizon].copy()
    d["name"] = d.district.map(display)
    d = d.sort_values("gain_pct")
    colors = np.where(d.gain_pct >= 0, T.ACCENT, T.BASELINE[0])
    fig = go.Figure(go.Bar(x=d.gain_pct, y=d.name, orientation="h", marker=dict(color=colors, cornerradius=3),
                           customdata=np.c_[d.model, d.naive, d.mean_cases],
                           hovertemplate=("%{y}: %{x:.1f}% lower error than naive<br>model MAE %{customdata[0]:.1f} · "
                                          "naive %{customdata[1]:.1f} · avg %{customdata[2]:.0f} cases/wk<extra></extra>")))
    fig.add_vline(x=0, line=dict(color=T.AXIS, width=1))
    T.style(fig, height, legend=False)
    fig.update_xaxes(title_text="% lower error than naive (negative = worse)", showgrid=True, gridcolor=T.GRID)
    fig.update_yaxes(showgrid=False)
    return fig


def coverage(tbl: pd.DataFrame, target: float = 0.8, height: int = 320) -> go.Figure:
    fig = go.Figure()
    x = [f"{h} wk" for h in tbl.horizon]
    fig.add_trace(go.Bar(x=x, y=tbl.raw, name="Raw quantile range", marker=dict(color=T.BASELINE[1], cornerradius=4),
                         hovertemplate="Raw: %{y:.1%}<extra>%{x}</extra>"))
    fig.add_trace(go.Bar(x=x, y=tbl.calibrated, name="Calibrated range", marker=dict(color=T.ACCENT, cornerradius=4),
                         hovertemplate="Calibrated: %{y:.1%}<extra>%{x}</extra>"))
    fig.add_hline(y=target, line=dict(color=T.INK_2, width=1, dash="dot"))
    fig.add_annotation(x=1, xref="paper", y=target, text=f"target {target:.0%}", showarrow=False, xanchor="right",
                       yanchor="bottom", font=dict(color=T.INK_2, size=11))
    T.style(fig, height)
    fig.update_layout(barmode="group", bargap=0.3, yaxis=dict(tickformat=".0%", range=[0.5, 0.9],
                                                             title="Share of outcomes inside the range"))
    return fig


def importance(imp: pd.DataFrame, horizon: int, top: int = 12, height: int = 420) -> go.Figure:
    t = imp[imp.horizon == horizon].nlargest(top, "share").iloc[::-1].copy()
    t["group"] = np.where(t.feature.str.startswith(WEATHER_PREFIXES), "Weather", "Case history & calendar")
    t["label"] = t.feature.map(lambda f: FEATURE_NAMES.get(f, f))
    fig = go.Figure()
    for group, color in (("Case history & calendar", T.ACCENT), ("Weather", T.RAIN)):
        d = t[t.group == group]
        fig.add_trace(go.Bar(x=d.share, y=d.label, orientation="h", name=group,
                             marker=dict(color=color, cornerradius=3),
                             hovertemplate="%{y}: %{x:.1%} of total gain<extra></extra>"))
    T.style(fig, height)
    fig.update_layout(barmode="overlay", yaxis=dict(categoryorder="array", categoryarray=list(t.label)))
    fig.update_xaxes(tickformat=".0%", showgrid=True, gridcolor=T.GRID)
    fig.update_yaxes(showgrid=False)
    return fig


# ----------------------------------------------------------------- command-centre homepage

def command_map(tbl: pd.DataFrame, height: int = 700, zoom: float = 6.8, n_labels: int = 9) -> go.Figure:
    """Central district map: faint 1° lat/lon graticule, alert markers in three tiers of emphasis
    (High: halo + outer ring; Elevated: halo; Normal: plain), each core separated from the halo by a dark ring,
    and the high-alert districts named with their central forecast. Same data and alert levels as risk_map;
    the legend is drawn in HTML around the map (with counts)."""
    fig = go.Figure()
    grid = dict(mode="lines", line=dict(color="rgba(34,211,238,0.09)", width=1), hoverinfo="skip", showlegend=False)
    for lat in range(6, 11):
        fig.add_trace(go.Scattermap(lat=[lat, lat], lon=[77.5, 84.5], **grid))
    for lon in range(79, 83):
        fig.add_trace(go.Scattermap(lat=[4.5, 11.0], lon=[lon, lon], **grid))
    size = 9 + 34 * np.sqrt(tbl.point.clip(lower=0) / max(tbl.point.max(), 1))
    tiers = {"High": (2.7, 0.07, 1.75, 0.20), "Elevated": (None, 0, 1.6, 0.14), "Normal": (None, 0, None, 0),
             "Unknown": (None, 0, None, 0)}
    for level in reversed(T.ALERT_ORDER):           # High drawn last, on top
        m = tbl.alert == level
        if not m.any():
            continue
        a, d, s_ = T.ALERT[level], tbl[m], size[m]
        outer, o_op, halo, h_op = tiers[level]
        for mult, op in ((outer, o_op), (halo, h_op)):
            if mult:
                fig.add_trace(go.Scattermap(lat=d.lat, lon=d.lon, mode="markers", hoverinfo="skip", showlegend=False,
                                            marker=dict(size=s_ * mult, color=a["color"], opacity=op)))
        fig.add_trace(go.Scattermap(lat=d.lat, lon=d.lon, mode="markers", hoverinfo="skip", showlegend=False,
                                    marker=dict(size=s_ + 4, color="#05090F", opacity=0.9)))
        fig.add_trace(go.Scattermap(
            lat=d.lat, lon=d.lon, mode="markers", name=level, showlegend=False,
            marker=dict(size=s_, color=a["color"], opacity=1.0 if level == "High" else 0.9 if level == "Elevated" else 0.7),
            customdata=np.c_[d.name, d.point, d.low, d.high, d.upper, d.cases_latest, d.ratio],
            hovertemplate=("<b>%{customdata[0]}</b> · " + a["icon"] + " " + level +
                           "<br>Forecast %{customdata[1]:,.0f} (80%: %{customdata[2]:,.0f}–%{customdata[3]:,.0f})"
                           "<br>Usual upper level %{customdata[4]:,.0f} · %{customdata[6]:.1f}×"
                           "<br>Latest week %{customdata[5]:,.0f}<extra></extra>")))
    labels = tbl[tbl.alert == "High"].nlargest(n_labels, "point")
    shift = (size[labels.index] / 2 + 4) * 360 / (512 * 2 ** zoom)
    fig.add_trace(go.Scattermap(lat=labels.lat, lon=labels.lon + shift, mode="markers+text",
                                text=[f"{n}  {v:,.0f}" for n, v in zip(labels.name, labels.point)],
                                marker=dict(size=1, opacity=0), textposition="middle right",
                                textfont=dict(color=T.INK, size=12), hoverinfo="skip", showlegend=False))
    fig.update_layout(map=dict(style="carto-darkmatter-nolabels", center=dict(lat=7.82, lon=80.68), zoom=zoom),
                      height=height, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      hoverlabel=dict(bgcolor="#0B1324", bordercolor=T.ALERT["High"]["color"]))
    return fig


def outbreak_timeline(nat: pd.DataFrame, above: pd.DataFrame, outlook: pd.DataFrame, latest: pd.Timestamp,
                      n_districts: int, height: int = 460) -> go.Figure:
    """National weekly cases with the endemic channel, the 1-4 week outlook (sum of district central
    forecasts, no range: district ranges do not add up), and a strip counting districts above their
    usual upper level each week."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.76, 0.24], vertical_spacing=0.06)
    _band(fig, nat.week_start, nat.typical, nat.upper, T.CHANNEL_SOFT, "Usual range", row=1, col=1)
    fig.add_trace(go.Scatter(x=nat.week_start, y=nat.upper, name="Usual upper level",
                             line=dict(color=T.CHANNEL, width=1.1, dash="dot"),
                             hovertemplate="Usual upper %{y:,.0f}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=nat.week_start, y=nat.cases, name="Reported cases",
                             line=dict(color=T.ACCENT, width=2.2), fill="tozeroy", fillcolor="rgba(45,212,191,0.07)",
                             hovertemplate="Reported %{y:,.0f}<extra></extra>"), row=1, col=1)
    last = nat[nat.week_start == latest].cases.iloc[0]
    ox = pd.concat([pd.Series([latest]), outlook.target_week], ignore_index=True)
    oy = pd.concat([pd.Series([last]), outlook.point], ignore_index=True)
    fig.add_trace(go.Scatter(x=ox, y=oy, name="Outlook (sum of district forecasts)", mode="lines+markers",
                             line=dict(color=T.ACCENT_2, width=2, dash="dash"),
                             marker=dict(size=6, color=T.ACCENT_2, line=dict(width=0)),
                             hovertemplate="Outlook %{y:,.0f}<extra></extra>"), row=1, col=1)
    fig.add_vrect(x0=latest, x1=outlook.target_week.max() + pd.Timedelta(days=3),
                  fillcolor="rgba(34,211,238,0.05)", line_width=0, row=1, col=1)
    peak = nat.loc[nat.cases.idxmax()]
    fig.add_annotation(x=peak.week_start, y=peak.cases, text=f"peak {peak.cases:,.0f} · {peak.week_start:%d %b %Y}",
                       showarrow=True, arrowhead=0, arrowcolor=T.INK_3, ax=-70, ay=-6, xanchor="right",
                       font=dict(color=T.INK, size=11), row=1, col=1)
    colors = [f"rgba(239,90,91,{0.18 + 0.82 * min(v / max(n_districts * 0.6, 1), 1):.2f})" for v in above.n]
    fig.add_trace(go.Bar(x=above.week_start, y=above.n, marker=dict(color=colors, line=dict(width=0)),
                         name="Districts above usual upper level", showlegend=False,
                         hovertemplate="%{y} of " + str(n_districts) + " districts above usual upper<extra></extra>"),
                  row=2, col=1)
    T.style(fig, height)
    fig.update_layout(hovermode="x unified", bargap=0.15,
                      legend=dict(orientation="h", y=1.04, yanchor="bottom", x=0, font=dict(size=11)))
    fig.update_yaxes(title_text="Cases per week", rangemode="tozero", row=1, col=1)
    fig.update_yaxes(title_text="Districts", range=[0, n_districts], dtick=13, row=2, col=1)
    fig.update_xaxes(showgrid=True, gridcolor="rgba(22,34,58,0.6)", row=2, col=1)
    return fig
