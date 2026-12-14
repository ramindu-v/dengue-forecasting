"""Tests for data cleaning, interval calibration and alert logic added in the upgrade."""

import numpy as np
import pandas as pd
import pytest

import dengue as D
import fetch_dengue as F


def test_parse_dates_accepts_both_upstream_formats():
    s = pd.Series(["12/23/2006", "5/4/2026", "2026-05-18"])
    out = F.parse_dates(s)
    assert list(out.dt.strftime("%Y-%m-%d")) == ["2006-12-23", "2026-05-04", "2026-05-18"]


def test_quality_warnings_flag_copied_week_and_collapse():
    weeks = pd.date_range("2026-01-03", periods=5, freq="7D")
    rows = []
    for w, (a, b) in zip(weeks, [(100, 50), (120, 60), (120, 60), (110, 55), (10, 5)]):
        rows += [{"week_start": w, "district": "A", "cases": a}, {"week_start": w, "district": "B", "cases": b}]
    msgs = F.quality_warnings(pd.DataFrame(rows))
    assert any("2026-01-17" in m and "identical" in m for m in msgs)
    assert any("2026-01-31" in m and "national total" in m for m in msgs)
    assert len(msgs) == 2


def test_exclusions_drop_trailing_weeks(tmp_path):
    weeks = pd.date_range("2026-01-03", periods=6, freq="7D")
    df = pd.DataFrame([{"week_start": w, "district": d, "cases": i}
                       for i, w in enumerate(weeks) for d in ("A", "B")])
    cases = tmp_path / "c.csv"
    df.to_csv(cases, index=False)
    excl = tmp_path / "e.csv"
    pd.DataFrame({"week_start": [weeks[2], weeks[-1]], "reason": ["x", "y"]}).to_csv(excl, index=False)
    panel = D.load_cases(cases, excl)
    assert panel.week_start.max() == weeks[-2]                       # trailing week dropped
    assert panel[panel.week_start == weeks[2]].cases.tolist() == [2, 2]   # inside gap interpolated
    assert len(D.load_cases(cases, None)) == 12


def test_real_exclusions_are_applied():
    panel = D.load_cases()
    excluded = D.load_exclusions().week_start
    assert panel.week_start.max() < excluded.min()


def test_weather_after_last_case_week_is_not_piled_into_it(tmp_path):
    days = pd.date_range("2026-01-03", "2026-02-28", freq="D")
    w = pd.DataFrame({"date": days, "district": "A", "rain_mm": 1.0, "temp_c": 27.0, "humidity_pct": 80.0})
    path = tmp_path / "w.csv"
    w.to_csv(path, index=False)
    weeks = pd.date_range("2026-01-03", periods=3, freq="7D")
    weekly = D.load_weather(path, weeks)
    assert list(weekly.week_start) == list(weeks)          # last week kept with exactly its own 7 days
    assert (weekly.rain_mm == 7).all()


def test_weather_week_with_missing_days_is_dropped(tmp_path):
    days = pd.date_range("2026-01-03", periods=14, freq="D")
    w = pd.DataFrame({"date": days, "district": "A", "rain_mm": 1.0, "temp_c": 27.0, "humidity_pct": 80.0})
    w.loc[10, ["rain_mm", "temp_c", "humidity_pct"]] = np.nan
    path = tmp_path / "w.csv"
    w.to_csv(path, index=False)
    weekly = D.load_weather(path, pd.date_range("2026-01-03", periods=2, freq="7D"))
    assert len(weekly) == 1


def test_widen_identity_and_monotonic():
    point, low, high = np.array([10.0, 50]), np.array([5.0, 30]), np.array([20.0, 90])
    lo1, hi1 = D.widen(point, low, high, 1.0)
    np.testing.assert_allclose(lo1, low)
    np.testing.assert_allclose(hi1, high)
    lo2, hi2 = D.widen(point, low, high, 1.5)
    assert (lo2 <= low).all() and (hi2 >= high).all() and (lo2 >= 0).all()


def test_calibration_factor_reaches_target():
    rng = np.random.default_rng(0)
    n = 4000
    point = np.full(n, 50.0)
    actual = np.expm1(np.log1p(point) + rng.normal(0, 0.5, n))
    res = pd.DataFrame({"point": point, "low": np.expm1(np.log1p(point) - 0.4),
                        "high": np.expm1(np.log1p(point) + 0.4), "target_cases": actual})
    k = D.calibration_factor(res)
    assert k > 1
    lo, hi = D.widen(res.point, res.low, res.high, k)
    assert ((actual >= lo) & (actual <= hi)).mean() >= 0.8


def test_choose_alert_a_prefers_stable_plateau():
    # a single spike at 0.0 beats nothing on average; the plateau 0.4-0.6 should win
    f1 = {0.0: 0.70, 0.1: 0.55, 0.2: 0.55, 0.3: 0.60, 0.4: 0.66, 0.5: 0.67, 0.6: 0.66, 0.7: 0.5}
    assert D.choose_alert_a(f1) == 0.5


def test_alert_levels_match_scalar_version():
    rng = np.random.default_rng(1)
    point, upper = rng.uniform(0, 100, 500), rng.uniform(0, 60, 500)
    upper[::25] = np.nan
    alert_val = point * rng.uniform(1, 1.5, 500)
    vec = D.alert_levels(point, alert_val, upper)
    scalar = [D.alert_level(p, a, u) for p, a, u in zip(point, alert_val, upper)]
    assert list(vec) == scalar


def test_lightgbm_params_are_deterministic():
    assert D.LGB_PARAMS.get("deterministic") is True


def test_zero_runs_finds_known_monaragala_gap():
    df = pd.read_csv(D.DATA / "dengue_weekly.csv", parse_dates=["week_start"])
    runs = F.zero_runs(df)
    m = runs[runs.district == "Monaragala"]
    assert (m.weeks >= 70).any()
    assert set(runs.columns) == {"district", "first_week", "last_week", "weeks"}
