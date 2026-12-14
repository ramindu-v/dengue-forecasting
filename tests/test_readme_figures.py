"""The README's static charts and the statements next to them must come from the current outputs."""

import re

import pandas as pd
import pytest

import make_figures as MF
from dashboard.data import OUT, ROOT, load_bundle, rain_lag_correlation

README = (ROOT / "README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def bundle():
    return load_bundle()


def test_figures_build_from_outputs(tmp_path, monkeypatch, bundle):
    monkeypatch.setattr(MF, "IMG", tmp_path)
    res = MF.main()
    for name in ("national_trend", "seasonality", "rain_lag", "forecast_vs_actual"):
        assert (tmp_path / f"{name}.png").stat().st_size > 20_000
    # The national chart runs to the last week in the outputs, including the 2026 wave.
    national = pd.read_csv(OUT / "national.csv", parse_dates=["week_start"])
    assert res["national"]["last"][0] == national.week_start.max().date()
    assert res["national"]["peak_2026"][1] == national[national.week_start.dt.year == 2026].cases.max()
    # The backtest panels use the calibrated ranges.
    fva = res["forecast_vs_actual"]
    for _, row in fva.iterrows():
        b = bundle.bt[(bundle.bt.district == row.district) & (bundle.bt.test_year == row.year)
                      & (bundle.bt.horizon == 4)]
        assert row.inside == ((b.target_cases >= b.low) & (b.target_cases <= b.high)).sum()


def test_readme_rain_lag_statement_matches_data(bundle):
    rl = rain_lag_correlation(bundle.hist)
    best = rl.loc[rl.r.idxmax()]
    assert f"**{int(best.lag)} weeks later**" in README
    assert f"r = {best.r:.3f}" in README


def test_readme_backtest_example_numbers_match(bundle):
    b = bundle.bt[(bundle.bt.district == "Colombo") & (bundle.bt.test_year == 2023) & (bundle.bt.horizon == 4)]
    model = (b.point - b.target_cases).abs().mean()
    naive = (b.naive - b.target_cases).abs().mean()
    assert f"error {model:.0f} vs {naive:.0f} cases a week" in README


def test_every_readme_image_exists():
    refs = set(re.findall(r"images/[\w.-]+\.png", README))
    assert refs, "README should show images"
    missing = [r for r in refs if not (ROOT / r).exists()]
    assert not missing, missing
