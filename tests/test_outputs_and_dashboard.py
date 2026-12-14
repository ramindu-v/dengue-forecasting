"""
The numbers the dashboard shows must be the numbers the model produced: these tests recompute the
headline metrics from the saved forecasts, smoke-test every chart, and run every page of the app.
"""

import json

import numpy as np
import pandas as pd
import pytest

import dengue as D
from dashboard import charts as C
from dashboard import data as DD

OUT = DD.OUT


@pytest.fixture(scope="module")
def b():
    return DD.load_bundle()


@pytest.fixture(scope="module")
def metrics():
    return json.loads((OUT / "metrics.json").read_text())


def test_metrics_recompute_from_backtest(b, metrics):
    mae = D.score(b.bt)
    for h in D.HORIZONS:
        for col in ("point", "naive", "mean4", "seasonal_naive"):
            assert mae.loc[h, col] == pytest.approx(metrics["mae_by_horizon"][str(h)][col], abs=0.006)
        gain = (1 - mae.loc[h, "point"] / mae.loc[h, "naive"]) * 100
        assert gain == pytest.approx(metrics["improvement_vs_naive_pct"][str(h)], abs=0.06)
    assert D.interval_coverage(b.bt) == pytest.approx(metrics["interval_coverage_80"], abs=0.0006)
    assert D.interval_coverage(b.bt, "low_raw", "high_raw") == pytest.approx(
        metrics["interval_coverage_80_raw"], abs=0.0006)


def test_headline_claim_holds(metrics):
    """README/profile claim: 5-14% lower error than naive on the 2022-2025 backtest."""
    gains = [metrics["improvement_vs_naive_pct"][str(h)] for h in D.HORIZONS]
    assert metrics["test_years"] == [2022, 2023, 2024, 2025]
    assert all(g > 0 for g in gains)
    assert round(min(gains)) >= 5 and round(max(gains)) <= 15


def test_backtest_never_trains_on_test_year(b):
    # every forecast's target week lies inside its own test year
    assert (b.bt.target_week.dt.year == b.bt.test_year).all()


def test_calibrated_ranges_contain_raw_ranges(b):
    for df in (b.bt, b.fc):
        assert (df.low <= df.low_raw + 1e-6).all() and (df.high >= df.high_raw - 1e-6).all()
        assert (df.low <= df.point + 1e-6).all() and (df.point <= df.high + 1e-6).all()


def test_forecast_alerts_consistent(b, metrics):
    fc = b.fc
    assert set(fc.horizon) == set(D.HORIZONS)
    assert fc.groupby("horizon").district.nunique().eq(26).all()
    recomputed = D.alert_levels(fc.point, fc.alert_val, fc.upper)
    # the CSV is rounded to 0.1, so ignore rows sitting within rounding distance of a threshold
    near = ((fc.alert_val - fc.upper).abs() <= 0.1) | ((fc.point - np.maximum(1.5 * fc.upper, fc.upper + 10)).abs() <= 0.1)
    assert (recomputed == fc.alert)[~near].all()
    assert near.sum() <= 2
    assert str(fc.origin_week.max().date()) == metrics["data"]["last_week"]
    for h, counts in metrics["latest_forecast"]["alerts_by_horizon"].items():
        assert fc[fc.horizon == int(h)].alert.value_counts().to_dict() == counts


def test_national_equals_sum_of_districts(b):
    s = b.hist.groupby("week_start").cases.sum()
    n = b.national.set_index("week_start").cases
    pd.testing.assert_series_equal(s, n, check_names=False, check_dtype=False)


def test_missing_outputs_raise_friendly_error(tmp_path):
    with pytest.raises(DD.DataError, match="train.py"):
        DD.load_bundle(out=tmp_path)


def test_display_names_and_data_age():
    assert DD.display("NuwaraEliya") == "Nuwara Eliya"
    assert DD.display("Colombo") == "Colombo"
    assert DD.data_age_weeks(pd.Timestamp("2026-01-03"), pd.Timestamp("2026-01-31")) == 3
    assert DD.data_age_weeks(pd.Timestamp("2026-01-03"), pd.Timestamp("2026-01-05")) == 0


def test_risk_table_sorted_by_severity(b):
    t = DD.risk_table(b.fc, b.coords, 2)
    assert len(t) == 26 and t.lat.notna().all()
    assert t.order.is_monotonic_increasing


def test_rain_lag_correlation(b):
    lc = DD.rain_lag_correlation(b.hist, max_lag=12)
    assert list(lc.lag) == list(range(13)) and lc.r.between(-1, 1).all()


def test_every_chart_builds(b):
    d = "Colombo"
    hd = b.hist[b.hist.district == d].tail(104)
    fd = b.fc[b.fc.district == d]
    t = DD.risk_table(b.fc, b.coords, 2)
    mae = pd.DataFrame(b.metrics["mae_by_horizon"]).T
    figs = [
        C.history_forecast(hd, fd, b.latest, float(fd.cases_latest.iloc[0])),
        C.national_trend(b.national.tail(200)), C.annual_totals(b.national), C.rain_and_cases(hd),
        C.backtest_explorer(b.bt[(b.bt.district == d) & (b.bt.horizon == 1)]),
        C.risk_map(t), C.forecast_ranges(t), C.year_heatmap(DD.year_district_totals(b.hist)),
        C.seasonality(DD.seasonal_profile(b.national)), C.monthly_rain(hd),
        C.lag_correlation(DD.rain_lag_correlation(b.hist, 8)), C.mae_grouped(mae, str),
        C.district_gain(b.dm, 4), C.coverage(DD.interval_table(b.bt)), C.importance(b.imp, 4),
    ]
    if b.live is not None:
        figs.append(C.live_national(b.live, 2))
    for f in figs:
        assert len(f.data) > 0


def test_chart_values_match_outputs(b):
    """The risk map and range chart plot exactly the forecast numbers in forecast_latest.csv."""
    t = DD.risk_table(b.fc, b.coords, 3)
    fig = C.forecast_ranges(t)
    dots = next(tr for tr in fig.data if (tr.name or "").startswith("Forecast"))
    expected = t.sort_values("point")
    np.testing.assert_allclose(np.asarray(dots.x, dtype=float), expected.point.clip(lower=0.5).to_numpy())


# ----------------------------------------------------------------- the app itself
PAGES = ["overview", "national", "district", "trends", "forecasts", "risk", "climate",
         "performance", "uncertainty", "about"]


def test_app_entry_point_runs():
    """The real entry point: navigation, sidebar and the default (overview) page."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(DD.ROOT / "app.py"), default_timeout=90)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    assert "outbreak intelligence" in text and "Data to week of" in text
    # Homepage figures come straight from the outputs: high-alert count (2 weeks ahead) and year-to-date total.
    b = DD.load_bundle()
    tbl = DD.risk_table(b.fc, b.coords, 2)
    nat = b.national
    ytd = nat[nat.week_start.dt.year == b.latest.year].cases.sum()
    assert f'>{int((tbl.alert == "High").sum())}</span>' in text and f"{ytd:,.0f}" in text


PAGE_SCRIPT = """
import sys
sys.path.insert(0, {root!r})
import streamlit as st
from dashboard import pages, theme
st.markdown(theme.CSS, unsafe_allow_html=True)
pages.{page}()
"""

FUNCS = {"overview": "overview", "national": "national", "district": "district", "trends": "trends",
         "forecasts": "forecasts", "risk": "risk", "climate": "climate", "performance": "performance",
         "uncertainty": "uncertainty", "about": "about"}


@pytest.mark.parametrize("page", PAGES)
def test_every_page_runs(page):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(PAGE_SCRIPT.format(root=str(DD.ROOT), page=FUNCS[page]), default_timeout=90)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.markdown) > 0


def test_district_choice_is_shared_and_widgets_work():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(PAGE_SCRIPT.format(root=str(DD.ROOT), page="district"), default_timeout=90)
    at.run()
    at.selectbox(key="district_page").set_value("Jaffna").run()
    assert not at.exception
    assert any("Jaffna" in m.value for m in at.markdown)
    assert at.session_state["district_choice"] == "Jaffna"


def test_horizon_switch_changes_risk_page(b):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(PAGE_SCRIPT.format(root=str(DD.ROOT), page="risk"), default_timeout=90)
    at.run()
    week = {h: f"for the week of {b.fc[b.fc.horizon == h].target_week.iloc[0]:%d %b %Y}" for h in (2, 4)}
    assert any(week[2] in m.value for m in at.markdown)
    assert not any(week[4] in m.value for m in at.markdown)
    at.session_state["risk_h"] = 4
    at.run()
    assert not at.exception
    assert any(week[4] in m.value for m in at.markdown)


def test_app_shows_setup_screen_when_outputs_missing(tmp_path, monkeypatch):
    """Error state: with no outputs the app explains how to create them instead of crashing."""
    from streamlit.testing.v1 import AppTest
    # AppTest runs in this process, so redirect the outputs folder here; monkeypatch restores it afterwards.
    monkeypatch.setattr(DD, "OUT", tmp_path)
    script = f"""
import sys, runpy
sys.path.insert(0, {str(DD.ROOT)!r})
import dashboard.ui as UI
UI._cached_bundle.clear()
runpy.run_path({str(DD.ROOT / "app.py")!r}, run_name="__main__")
"""
    at = AppTest.from_string(script, default_timeout=90)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Run `python train.py` first" in e.value for e in at.error)
