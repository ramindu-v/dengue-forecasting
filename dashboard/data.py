"""
Loading and light preparation of the files written by train.py.

Everything here is plain pandas (no Streamlit), so it can be unit-tested; the app wraps the
loaders in st.cache_data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DATA = ROOT / "data"

REQUIRED = ["forecast_latest.csv", "history.csv", "backtest.csv", "feature_importance.csv",
            "metrics.json", "national.csv", "district_metrics.csv"]

# Source spellings -> display names (the data keeps the source spelling)
DISPLAY_NAMES = {"NuwaraEliya": "Nuwara Eliya", "Hambanthota": "Hambantota", "Kalmune": "Kalmunai"}

FEATURE_NAMES = {
    "y_lag0": "Cases this week", "y_lag1": "Cases 1 wk ago", "y_lag2": "Cases 2 wks ago",
    "y_lag3": "Cases 3 wks ago", "y_lag4": "Cases 4 wks ago", "y_lag5": "Cases 5 wks ago",
    "y_lag6": "Cases 6 wks ago", "y_lag7": "Cases 7 wks ago", "y_mean4": "Avg last 4 wks",
    "y_mean8": "Avg last 8 wks", "y_mean13": "Avg last 13 wks", "y_mean26": "Avg last 26 wks",
    "y_std8": "Volatility (8 wks)", "y_trend4": "4-week trend", "y_hist_mean": "District's long-run level",
    "nat_lag0": "National cases", "nat_trend4": "National trend", "woy_sin": "Time of year (sin)",
    "woy_cos": "Time of year (cos)", "y_last_year": "Same week last year",
    "y_last_year_mean3": "Same season last year", "district": "District",
    "rain_0_3": "Rain 0–3 wks ago", "rain_4_7": "Rain 4–7 wks ago", "rain_8_11": "Rain 8–11 wks ago",
    "temp_0_3": "Temp 0–3 wks ago", "temp_4_7": "Temp 4–7 wks ago",
    "hum_0_3": "Humidity 0–3 wks ago", "hum_4_7": "Humidity 4–7 wks ago",
}
WEATHER_PREFIXES = ("rain_", "temp_", "hum_")


class DataError(RuntimeError):
    """The outputs needed by the dashboard are missing or unreadable."""


def display(name: str) -> str:
    return DISPLAY_NAMES.get(name, name)


def missing_files(out: Path | None = None) -> list[str]:
    out = OUT if out is None else out
    return [f for f in REQUIRED if not (out / f).exists()]


@dataclass
class Bundle:
    fc: pd.DataFrame
    hist: pd.DataFrame
    national: pd.DataFrame
    bt: pd.DataFrame
    live: pd.DataFrame | None
    imp: pd.DataFrame
    dm: pd.DataFrame
    coords: pd.DataFrame
    metrics: dict
    exclusions: pd.DataFrame

    @property
    def latest(self) -> pd.Timestamp:
        return self.fc.origin_week.max()

    @property
    def districts(self) -> list[str]:
        return sorted(self.fc.district.unique(), key=display)

    @property
    def has_weather(self) -> bool:
        return bool(self.metrics["data"].get("weather")) and "rain_mm" in self.hist


def load_bundle(out: Path | None = None, data: Path | None = None) -> Bundle:
    out = OUT if out is None else out          # resolved at call time, so the folder can be redirected
    data = DATA if data is None else data
    missing = missing_files(out)
    if missing:
        raise DataError("Missing output files: " + ", ".join(missing) + ". Run `python train.py` first.")
    try:
        fc = pd.read_csv(out / "forecast_latest.csv", parse_dates=["origin_week", "target_week"])
        hist = pd.read_csv(out / "history.csv", parse_dates=["week_start"])
        national = pd.read_csv(out / "national.csv", parse_dates=["week_start"])
        bt = pd.read_csv(out / "backtest.csv", parse_dates=["week_start", "target_week"])
        live_path = out / "live_check.csv"
        live = pd.read_csv(live_path, parse_dates=["week_start", "target_week"]) if live_path.exists() else None
        imp = pd.read_csv(out / "feature_importance.csv")
        dm = pd.read_csv(out / "district_metrics.csv")
        coords = pd.read_csv(data / "district_coords.csv")
        metrics = json.loads((out / "metrics.json").read_text())
        excl_path = data / "quality_exclusions.csv"
        exclusions = (pd.read_csv(excl_path, parse_dates=["week_start"]) if excl_path.exists()
                      else pd.DataFrame(columns=["week_start", "reason"]))
    except Exception as e:  # corrupted / wrong schema
        raise DataError(f"Could not read the model outputs: {e}") from e
    if fc.empty or hist.empty:
        raise DataError("The forecast or history file is empty. Re-run `python train.py`.")
    return Bundle(fc, hist, national, bt, live, imp, dm, coords, metrics, exclusions)


# ----------------------------------------------------------------- derived tables

def data_age_weeks(latest: pd.Timestamp, today: pd.Timestamp | None = None) -> int:
    """Whole weeks between the end of the latest reported week and today."""
    today = pd.Timestamp.today().normalize() if today is None else today
    return max(int((today - (latest + pd.Timedelta(days=6))).days // 7), 0)


def risk_table(fc: pd.DataFrame, coords: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """One row per district for the chosen horizon, sorted by alert severity then size."""
    from .theme import ALERT
    now = fc[fc.horizon == horizon].merge(coords, on="district", how="left").copy()
    now["name"] = now.district.map(display)
    now["ratio"] = np.where(now.upper > 0, now.point / now.upper, np.nan)
    now["order"] = now.alert.map(lambda a: ALERT[a]["order"])
    return now.sort_values(["order", "point"], ascending=[True, False]).reset_index(drop=True)


def year_district_totals(hist: pd.DataFrame, complete_years_only: bool = True) -> pd.DataFrame:
    h = hist.assign(year=hist.week_start.dt.year)
    if complete_years_only:
        weeks = h.groupby("year").week_start.nunique()
        h = h[h.year.isin(weeks[weeks >= 52].index)]
    return h.pivot_table(index="district", columns="year", values="cases", aggfunc="sum")


def seasonal_profile(national: pd.DataFrame) -> pd.DataFrame:
    """Share of each year's cases falling in each calendar month (complete years only)."""
    n = national.assign(year=national.week_start.dt.year, month=national.week_start.dt.month)
    weeks = n.groupby("year").week_start.nunique()
    n = n[n.year.isin(weeks[weeks >= 52].index)]
    m = n.groupby(["year", "month"]).cases.sum().reset_index()
    m["share"] = m.cases / m.groupby("year").cases.transform("sum")
    return m


def rain_lag_correlation(hist: pd.DataFrame, max_lag: int = 16) -> pd.DataFrame:
    """
    Correlation between weekly rainfall and dengue cases `lag` weeks LATER, after removing each
    district's usual seasonal pattern from both (anomalies vs the district's week-of-year mean).
    Pooled over all districts. Descriptive only: correlation is not causation.
    """
    h = hist.dropna(subset=["rain_mm"]).copy()
    h["woy"] = h.week_start.dt.isocalendar().week.clip(upper=52).astype(int)
    h["logc"] = np.log1p(h.cases)
    for c in ("logc", "rain_mm"):
        h[c + "_anom"] = h[c] - h.groupby(["district", "woy"])[c].transform("mean")
    h = h.sort_values(["district", "week_start"])
    rows = []
    for lag in range(max_lag + 1):
        future = h.groupby("district").logc_anom.shift(-lag)
        ok = future.notna()
        rows.append({"lag": lag, "r": float(np.corrcoef(h.rain_mm_anom[ok], future[ok])[0, 1])})
    return pd.DataFrame(rows)


def interval_table(bt: pd.DataFrame) -> pd.DataFrame:
    """Coverage and median width of the raw and calibrated 80% ranges, by horizon."""
    rows = []
    for h, g in bt.groupby("horizon"):
        rows.append({
            "horizon": int(h),
            "raw": float(((g.target_cases >= g.low_raw) & (g.target_cases <= g.high_raw)).mean()),
            "calibrated": float(((g.target_cases >= g.low) & (g.target_cases <= g.high)).mean()),
            "width_raw": float((g.high_raw - g.low_raw).median()),
            "width_cal": float((g.high - g.low).median()),
        })
    return pd.DataFrame(rows)
