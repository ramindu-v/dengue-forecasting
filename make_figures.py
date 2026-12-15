"""
make_figures.py: the static README figures, in the dashboard's dark style.

    python make_figures.py

Reads only files that train.py writes (outputs/) and uses the same calculations as the dashboard,
so the figures always match the app and the reported metrics. Nothing is trained or adjusted here.
Writes images/national_trend.png, seasonality.png, rain_lag.png and forecast_vs_actual.png.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from dashboard import theme as T  # noqa: E402
from dashboard.data import OUT, load_bundle, rain_lag_correlation  # noqa: E402

IMG = Path(__file__).parent / "images"
SOURCE = "Data: Epidemiology Unit, Ministry of Health, Sri Lanka (via denguedatahub)"
WEATHER_SOURCE = "Weather: NASA POWER"
COMMA = FuncFormatter(lambda v, _: f"{v:,.0f}")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Inter", "Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 11,
    "figure.facecolor": T.SURFACE,
    "axes.facecolor": T.SURFACE,
    "axes.edgecolor": T.AXIS,
    "axes.labelcolor": T.INK_2,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": T.GRID,
    "grid.linewidth": 1,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "xtick.color": T.INK_2,
    "ytick.color": T.INK_2,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "text.color": T.INK,
    "legend.frameon": False,
    "legend.labelcolor": T.INK_2,
    "savefig.facecolor": T.SURFACE,
})


def frame(fig, title, subtitle, source):
    """Left-aligned title, subtitle and source line, as on the dashboard cards."""
    fig.text(0.012, 0.975, title, ha="left", va="top", fontsize=16, fontweight="bold", color=T.INK)
    fig.text(0.012, 0.915, subtitle, ha="left", va="top", fontsize=11, color=T.INK_2)
    fig.text(0.012, 0.02, source, ha="left", va="bottom", fontsize=9, color=T.INK_3)


def save(fig, name):
    path = IMG / name
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print("wrote", path)


# ----------------------------------------------------------------------------- figures

def national_trend(national: pd.DataFrame):
    n = national.sort_values("week_start")
    fig, ax = plt.subplots(figsize=(13, 4.8))
    fig.subplots_adjust(left=0.06, right=0.985, top=0.80, bottom=0.13)
    ax.fill_between(n.week_start, n.cases, color=T.ACCENT, alpha=0.14, linewidth=0)
    ax.plot(n.week_start, n.cases, color=T.ACCENT, linewidth=1.6)
    ax.yaxis.set_major_formatter(COMMA)
    ax.set_ylabel("Cases per week")
    ax.set_ylim(0, n.cases.max() * 1.15)
    ax.set_xlim(n.week_start.min(), n.week_start.max() + pd.Timedelta(days=120))
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    def mark(row, text, dx):
        ax.annotate(text, xy=(row.week_start, row.cases), xytext=(dx, -4), textcoords="offset points",
                    ha="right" if dx < 0 else "left", va="center", fontsize=10, color=T.INK,
                    arrowprops=dict(arrowstyle="-", color=T.INK_3, linewidth=1))
        ax.plot(row.week_start, row.cases, "o", color=T.ACCENT, markersize=6,
                markeredgecolor=T.SURFACE, markeredgewidth=2)

    p17 = n[n.week_start.dt.year == 2017].nlargest(1, "cases").iloc[0]
    p26 = n[n.week_start.dt.year == 2026].nlargest(1, "cases").iloc[0]
    mark(p17, f"2017 epidemic: peak {p17.cases:,.0f} a week ({p17.week_start:%d %b})", -24)
    mark(p26, f"2026 wave: peak {p26.cases:,.0f}\n({p26.week_start:%d %b})", -24)

    last = n.iloc[-1]
    frame(fig, "Weekly reported dengue cases, Sri Lanka (all 26 districts)",
          f"{n.week_start.min():%b %Y} to the week of {last.week_start:%d %b %Y} "
          f"(latest week: {last.cases:,.0f} cases)", SOURCE)
    save(fig, "national_trend.png")
    return {"peak_2017": (p17.week_start.date(), p17.cases), "peak_2026": (p26.week_start.date(), p26.cases),
            "last": (last.week_start.date(), last.cases)}


def seasonality(national: pd.DataFrame):
    n = national.copy()
    n["year"] = n.week_start.dt.year
    n["month"] = n.week_start.dt.month
    # Average weekly cases in each calendar month of each year, then the median over years:
    # weekly averages avoid 4- vs 5-week months and partial months at the ends of the series.
    monthly = n.groupby(["year", "month"]).cases.mean().reset_index()
    prof = monthly.groupby("month").cases.agg(["median", lambda s: s.quantile(0.25),
                                               lambda s: s.quantile(0.75), "size"])
    prof.columns = ["median", "q25", "q75", "years"]
    labels = pd.to_datetime(prof.index.astype(str), format="%m").strftime("%b")
    high = prof["median"] >= prof["median"].mean()

    fig, ax = plt.subplots(figsize=(12, 5.0))
    fig.subplots_adjust(left=0.07, right=0.985, top=0.74, bottom=0.13)
    x = np.arange(12)
    ax.bar(x, prof["median"], width=0.72, color=np.where(high, T.ACCENT, T.BASELINE[2]), zorder=2)
    ax.vlines(x, prof.q25, prof.q75, color=T.INK_2, linewidth=1.4, zorder=3)
    ax.set_xticks(x, labels)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(COMMA)
    ax.set_ylabel("Cases per week")
    ax.set_ylim(0, prof.q75.max() * 1.12)
    h1 = plt.Rectangle((0, 0), 1, 1, color=T.ACCENT)
    h2 = plt.Rectangle((0, 0), 1, 1, color=T.BASELINE[2])
    (ln,) = ax.plot([], [], color=T.INK_2, linewidth=1.4)
    fig.legend([h1, h2, ln], ["Above the average month", "Below the average month", "Middle 50% of years"],
               loc="upper left", ncol=3, bbox_to_anchor=(0.006, 0.86), fontsize=10)
    first, last = n.week_start.min(), n.week_start.max()
    frame(fig, "Typical weekly dengue cases by month, Sri Lanka",
          f"Median over years of each month's average weekly cases, all districts "
          f"({first:%b %Y} – {last:%b %Y})", SOURCE)
    save(fig, "seasonality.png")
    return prof.assign(month=labels)


def rain_lag(hist: pd.DataFrame):
    rl = rain_lag_correlation(hist)  # the same function the dashboard's Weather & climate page uses
    best = rl.loc[rl.r.idxmax()]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    fig.subplots_adjust(left=0.08, right=0.985, top=0.79, bottom=0.16)
    colors = np.where(rl.lag == best.lag, T.ACCENT, T.RAIN)
    ax.bar(rl.lag, rl.r, width=0.72, color=colors, zorder=2)
    ax.axhline(0, color=T.AXIS, linewidth=1)
    ax.annotate(f"peak: {int(best.lag)} weeks, r = {best.r:.3f}", xy=(best.lag, best.r),
                xytext=(0, 8), textcoords="offset points", ha="center", fontsize=10, color=T.INK)
    ax.set_xticks(rl.lag)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Weeks between the rainfall and the cases")
    ax.set_ylabel("Correlation (r)")
    ax.set_ylim(min(0, rl.r.min()) * 1.3, rl.r.max() * 1.25)
    frame(fig, "How long after rain do dengue cases rise?",
          "Correlation between weekly rain and log cases N weeks later, after removing each district's usual "
          "seasonal pattern from both;\nall 26 districts pooled. Descriptive only: correlation is not causation.",
          f"{SOURCE} · {WEATHER_SOURCE}")
    fig.texts[1].set_y(0.925)
    save(fig, "rain_lag.png")
    return rl


def forecast_vs_actual(bt: pd.DataFrame, panels=(("Colombo", 2023), ("Kandy", 2024)), horizon=4):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6))
    fig.subplots_adjust(left=0.055, right=0.985, top=0.70, bottom=0.11, wspace=0.14)
    stats = []
    for ax, (district, year) in zip(axes, panels):
        b = bt[(bt.district == district) & (bt.test_year == year) & (bt.horizon == horizon)].sort_values("target_week")
        inside = int(((b.target_cases >= b.low) & (b.target_cases <= b.high)).sum())
        mae_m = float((b.point - b.target_cases).abs().mean())
        mae_n = float((b.naive - b.target_cases).abs().mean())
        stats.append({"district": district, "year": year, "weeks": len(b), "inside": inside,
                      "mae_model": mae_m, "mae_naive": mae_n})
        ax.fill_between(b.target_week, b.low, b.high, color=T.ACCENT, alpha=0.18, linewidth=0,
                        label="80% range (calibrated)")
        ax.plot(b.target_week, b.naive, color=T.BASELINE[0], linewidth=1.3, linestyle=(0, (2, 2)),
                label="Naive (same as 4 weeks earlier)")
        ax.plot(b.target_week, b.target_cases, color=T.INK, linewidth=1.8, label="Reported")
        ax.plot(b.target_week, b.point, color=T.ACCENT, linewidth=2.2, label="Forecast made 4 weeks earlier")
        ax.set_title(f"{district}, {year}", loc="left", fontsize=12.5, fontweight="bold", color=T.INK, pad=22)
        ax.text(0, 1.02, f"Range held {inside} of {len(b)} weeks · error {mae_m:.0f} vs naive {mae_n:.0f} "
                f"cases a week", transform=ax.transAxes, fontsize=9.5, color=T.INK_2)
        ax.yaxis.set_major_formatter(COMMA)
        ax.set_ylim(0, max(b.high.max(), b.target_cases.max(), b.naive.max()) * 1.08)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    axes[0].set_ylabel("Cases per week")
    handles, labels = axes[0].get_legend_handles_labels()
    order = [2, 3, 0, 1]
    fig.legend([handles[i] for i in order], [labels[i] for i in order], loc="upper left",
               bbox_to_anchor=(0.006, 0.88), ncol=4, fontsize=10)
    frame(fig, "Backtest: forecasts made 4 weeks ahead vs what was reported",
          "Each forecast uses only data available at the time (expanding-window backtest, test years "
          "2022–2025).", SOURCE)
    save(fig, "forecast_vs_actual.png")
    return pd.DataFrame(stats)


def main():
    b = load_bundle()
    national = pd.read_csv(OUT / "national.csv", parse_dates=["week_start"])
    out = {
        "national": national_trend(national),
        "seasonality": seasonality(national),
        "rain_lag": rain_lag(b.hist),
        "forecast_vs_actual": forecast_vs_actual(b.bt),
    }
    return out


if __name__ == "__main__":
    res = main()
    print(res["national"])
    print(res["seasonality"].round(0).to_string())
    print(res["rain_lag"].round(4).to_string(index=False))
    print(res["forecast_vs_actual"].round(1).to_string(index=False))
