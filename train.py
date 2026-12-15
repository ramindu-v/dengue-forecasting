"""
train.py
Runs the whole modelling pipeline and saves everything the app needs.

    python train.py            # with weather (if data/weather_daily.csv exists)
    python train.py --fast     # skip the slow weather-vs-no-weather comparison

Steps
  1. Validation backtest 2019-2021: calibrates the 80% ranges and chooses the alert setting.
  2. Test backtest 2022-2025: the headline results (nothing here is tuned on these years).
  3. Out-of-sample check on the current year so far (reported separately from the headline).
  4. Final models on all data + the latest 1-4 week forecasts with alerts.

Outputs (folder `outputs/`)
  backtest.csv           every test-year forecast (2022-2025) with actuals, baselines and alerts
  live_check.csv         the same for the current year so far (if there is data for it)
  metrics.json           headline numbers: MAE vs baselines, interval coverage, alert accuracy
  district_metrics.csv   backtest error per district and horizon
  forecast_latest.csv    1-4 week forecasts for every district from the latest data, with alerts
  feature_importance.csv which inputs the models rely on
  history.csv            weekly cases + endemic channel + weather, per district
  national.csv           national weekly cases + national endemic channel + mean rainfall
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import dengue as D

OUT = Path(__file__).parent / "outputs"
MODELS = Path(__file__).parent / "models"
TEST_YEARS = (2022, 2023, 2024, 2025)
VALIDATION_YEARS = (2019, 2020, 2021)   # used only to calibrate ranges and choose the alert setting
ALERT_GRID = np.round(np.arange(0, 1.01, 0.1), 1)


def rounded(df: pd.DataFrame, decimals: int) -> pd.DataFrame:
    """Round the numeric columns only (pandas warns when asked to round dates)."""
    num = df.select_dtypes("number").columns
    return df.assign(**{c: df[c].round(decimals) for c in num})


def with_channel(res: pd.DataFrame, channel: pd.DataFrame) -> pd.DataFrame:
    """Attach the endemic channel (usual level / upper line) of each forecast's TARGET week."""
    ch = channel.rename(columns={"week_start": "target_week"})
    return res.merge(ch, on=["district", "target_week"], how="left")


def alert_scores(res: pd.DataFrame, col: str) -> dict:
    """How well does a forecast column predict that a district-week will be above its upper line?"""
    m = res.dropna(subset=["upper"])
    actual = m["target_cases"] > m["upper"]
    pred = m[col] > m["upper"]
    tp, fp, fn = (actual & pred).sum(), (~actual & pred).sum(), (actual & ~pred).sum()
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(float(precision), 3), "recall": round(float(recall), 3),
            "f1": round(float(f1), 3), "actual_alert_rate": round(float(actual.mean()), 3)}


def high_alert_scores(res: pd.DataFrame) -> dict:
    """How often did a 'High' alert come true?"""
    m = res[res.alert == "High"]
    if m.empty:
        return {"n": 0}
    return {"n": int(len(m)),
            "share_above_upper": round(float((m.target_cases > m.upper).mean()), 3),
            "share_above_1_5x_upper": round(float((m.target_cases > 1.5 * m.upper).mean()), 3)}


def calibrate(res: pd.DataFrame, k: dict) -> pd.DataFrame:
    """Keep the raw quantile range as low_raw/high_raw; low/high become the calibrated range."""
    res = res.rename(columns={"low": "low_raw", "high": "high_raw"})
    kk = res["horizon"].map(k)
    res["low"], res["high"] = D.widen(res["point"], res["low_raw"], res["high_raw"], kk)
    return res


def add_alerts(res: pd.DataFrame, alert_a: dict) -> pd.DataFrame:
    res["alert_val"] = D.alert_value(res["point"], res["high"], res["horizon"].map(alert_a))
    res["alert"] = D.alert_levels(res["point"], res["alert_val"], res["upper"])
    return res


def summarise(res: pd.DataFrame) -> dict:
    """Accuracy summary for one set of backtest forecasts."""
    mae = D.score(res)
    return {
        "mae_by_horizon": mae.round(2).to_dict(orient="index"),
        "improvement_vs_naive_pct": ((1 - mae["point"] / mae["naive"]) * 100).round(1).to_dict(),
        "mean_error_by_horizon": (res.point - res.target_cases).groupby(res.horizon).mean().round(2).to_dict(),
        "interval_coverage_80": round(D.interval_coverage(res), 3),
        "interval_coverage_80_raw": round(D.interval_coverage(res, "low_raw", "high_raw"), 3),
        "coverage_by_horizon": res.groupby("horizon").apply(D.interval_coverage).round(3).to_dict(),
        "coverage_raw_by_horizon": res.groupby("horizon")
                                      .apply(lambda r: D.interval_coverage(r, "low_raw", "high_raw"))
                                      .round(3).to_dict(),
    }


def main(fast: bool = False):
    OUT.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)

    panel = D.load_cases()
    weeks = pd.DatetimeIndex(panel.week_start.unique()).sort_values()
    weather = D.load_weather(weeks=weeks)
    has_weather = weather is not None
    latest_week = panel.week_start.max()
    print(f"Cases: {panel.week_start.min().date()} -> {latest_week.date()}, "
          f"{panel.district.nunique()} districts | weather: {'yes' if has_weather else 'NO'}")

    base = D.base_features(panel, weather)
    channel = D.channel_table(panel)

    # ---- 1. Validation years: calibrate the ranges, then choose the alert setting ----------
    print("Validation backtest 2019-2021 (calibration + alert setting)...")
    val = with_channel(D.backtest(base, VALIDATION_YEARS, use_weather=has_weather), channel)
    k = {h: D.calibration_factor(val[val.horizon == h]) for h in D.HORIZONS}
    val = calibrate(val, k)
    alert_a, alert_f1_curve = {}, {}
    for h in D.HORIZONS:
        v = val[val.horizon == h].copy()
        f1 = {}
        for a in ALERT_GRID:
            v["alert_val"] = D.alert_value(v["point"], v["high"], a)
            f1[float(a)] = alert_scores(v, "alert_val")["f1"]
        alert_a[h] = D.choose_alert_a(f1)
        alert_f1_curve[h] = f1

    # ---- 2. Test years: the headline results --------------------------------------------
    print("Test backtest 2022-2025 (expanding window)...")
    res = with_channel(D.backtest(base, TEST_YEARS, use_weather=has_weather), channel)
    res = add_alerts(calibrate(res, k), alert_a)
    res.to_csv(OUT / "backtest.csv", index=False)

    metrics = {
        "data": {"first_week": str(panel.week_start.min().date()),
                 "last_week": str(latest_week.date()),
                 "districts": int(panel.district.nunique()),
                 "rows": int(len(panel)), "weather": has_weather,
                 "weather_last_week": str(weather.week_start.max().date()) if has_weather else None,
                 "excluded_weeks": [str(w.date()) for w in D.load_exclusions().week_start]},
        "test_years": list(TEST_YEARS),
        "validation_years": list(VALIDATION_YEARS),
        **summarise(res),
        "mae_by_year": D.score(res, by="test_year").round(2).to_dict(orient="index"),
        "coverage_by_year": res.groupby("test_year").apply(D.interval_coverage).round(3).to_dict(),
        "interval_scale_k": k,
        "alert_threshold_a": alert_a,
        "alert_validation_f1": alert_f1_curve,
        "alerts": {f"h{h}": {"model": alert_scores(res[res.horizon == h], "alert_val"),
                             "model_central_forecast": alert_scores(res[res.horizon == h], "point"),
                             "naive": alert_scores(res[res.horizon == h], "naive"),
                             "high": high_alert_scores(res[res.horizon == h])}
                   for h in D.HORIZONS},
    }

    err = res.assign(model=(res.point - res.target_cases).abs(), naive=(res.naive - res.target_cases).abs())
    dm = err.groupby(["district", "horizon"])[["model", "naive"]].mean()
    dm["gain_pct"] = (1 - dm.model / dm.naive) * 100
    dm["mean_cases"] = err.groupby(["district", "horizon"]).target_cases.mean()
    dm.round(2).reset_index().to_csv(OUT / "district_metrics.csv", index=False)

    # ---- 3. Weather ablation (same backtest without weather features) --------------------
    if has_weather and not fast:
        print("Backtesting again WITHOUT weather for comparison...")
        res_nw = D.backtest(base, TEST_YEARS, use_weather=False)
        metrics["mae_without_weather"] = D.score(res_nw, cols=("point",))["point"].round(2).to_dict()

    # ---- 4. Out-of-sample check on the current year so far (not part of the headline) -----
    live_year = latest_week.year
    if live_year > max(TEST_YEARS) and (panel.week_start.dt.year == live_year).sum() > 0:
        print(f"Out-of-sample check on {live_year} so far...")
        live = with_channel(D.backtest(base, (live_year,), use_weather=has_weather), channel)
        if len(live):
            live = add_alerts(calibrate(live, k), alert_a)
            live.to_csv(OUT / "live_check.csv", index=False)
            metrics["live_check"] = {"year": live_year, "weeks": int(live.target_week.nunique()),
                                     **summarise(live)}

    # ---- 5. Final models on all data + latest forecast -----------------------------------
    print("Training final models on all data...")
    forecasts, importances = [], []
    for h in D.HORIZONS:
        df = D.horizon_features(base, h)
        feats = D.feature_columns(df)
        models = D.fit_models(df, feats)
        joblib.dump({"models": models, "features": feats, "interval_scale_k": k[h],
                     "alert_threshold_a": alert_a[h]}, MODELS / f"model_h{h}.pkl")

        now = df[df.week_start == latest_week]
        pred = D.predict(models, now, feats)
        f = pd.concat([now[["district", "week_start", "target_week", "cases"]], pred], axis=1)
        f["horizon"] = h
        forecasts.append(f)
        importances.append(pd.DataFrame({"feature": feats, "horizon": h,
                                         "gain": models["point"].booster_.feature_importance("gain")}))

    fc = pd.concat(forecasts, ignore_index=True)
    ch = pd.concat([D.channel_for_week(panel, w).assign(target_week=w) for w in fc.target_week.unique()])
    fc = calibrate(fc.merge(ch, on=["district", "target_week"], how="left"), k)
    fc = add_alerts(fc, alert_a)
    fc = fc.rename(columns={"week_start": "origin_week", "cases": "cases_latest"})
    rounded(fc, 1).to_csv(OUT / "forecast_latest.csv", index=False)

    imp = pd.concat(importances)
    imp["share"] = imp.gain / imp.groupby("horizon").gain.transform("sum")
    imp.to_csv(OUT / "feature_importance.csv", index=False)

    hist = panel.merge(channel, on=["district", "week_start"], how="left")
    if has_weather:
        hist = hist.merge(weather, on=["district", "week_start"], how="left")
    rounded(hist, 2).to_csv(OUT / "history.csv", index=False)

    nat_panel = panel.groupby("week_start", as_index=False).cases.sum().assign(district="Sri Lanka")
    national = nat_panel.merge(D.channel_table(nat_panel), on=["district", "week_start"], how="left")
    if has_weather:
        national = national.merge(weather.groupby("week_start", as_index=False)
                                  [["rain_mm", "temp_c", "humidity_pct"]].mean(), on="week_start", how="left")
    rounded(national.drop(columns="district"), 2).to_csv(OUT / "national.csv", index=False)

    metrics["latest_forecast"] = {
        "origin_week": str(latest_week.date()),
        "alerts_by_horizon": {int(h): g.alert.value_counts().to_dict() for h, g in fc.groupby("horizon")},
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

    # ---- Summary -------------------------------------------------------------------------
    print("\nMAE (cases per district per week) by horizon:")
    print(D.score(res).round(2).to_string())
    print("Gain vs naive %:", metrics["improvement_vs_naive_pct"])
    if "mae_without_weather" in metrics:
        print("Without weather:", metrics["mae_without_weather"])
    print(f"80% range coverage: {metrics['interval_coverage_80_raw']} raw -> "
          f"{metrics['interval_coverage_80']} calibrated (k = {k})")
    for h in D.HORIZONS:
        a = metrics["alerts"][f"h{h}"]
        print(f"Alert F1 h={h}: model {a['model']['f1']} (recall {a['model']['recall']}) "
              f"vs naive {a['naive']['f1']} (recall {a['naive']['recall']}), a={alert_a[h]} | High: {a['high']}")
    if "live_check" in metrics:
        lc = metrics["live_check"]
        print(f"Live check {lc['year']} ({lc['weeks']} weeks): MAE {lc['mae_by_horizon']}")
    print("Saved outputs/ and models/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true")
    main(**vars(ap.parse_args()))
