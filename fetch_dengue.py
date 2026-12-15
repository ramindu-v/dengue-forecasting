"""
fetch_dengue.py
Downloads the latest weekly dengue cases for Sri Lanka's districts and saves a clean CSV.

    python fetch_dengue.py

Source: the `denguedatahub` R package by Dr. Thiyanga S. Talagala (University of Sri Jayewardenepura),
which collects the Weekly Epidemiological Reports of the Epidemiology Unit, Ministry of Health,
Sri Lanka. https://github.com/thiyangt/denguedatahub

Output: data/dengue_weekly.csv  (week_start, report_year, report_week, district, cases)

After saving, the script runs quality checks (see `quality_warnings`) and prints any week that looks
like a reporting problem. Weeks confirmed as problems are listed by hand in
data/quality_exclusions.csv with the reason; `dengue.load_cases` treats them as missing.
"""

import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

URL = "https://raw.githubusercontent.com/thiyangt/denguedatahub/main/data/srilanka_weekly_data.rda"
OUT = Path(__file__).parent / "data" / "dengue_weekly.csv"


def parse_dates(s: pd.Series) -> pd.Series:
    """Upstream switched from m/d/Y to ISO dates in mid-2026, so accept both."""
    s = s.astype(str)
    iso = s.str.match(r"^\d{4}-\d{2}-\d{2}$")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    out[iso] = pd.to_datetime(s[iso], format="%Y-%m-%d")
    out[~iso] = pd.to_datetime(s[~iso], format="%m/%d/%Y")
    return out


def align_weeks(df: pd.DataFrame) -> pd.DataFrame:
    """
    A few reports start a day or two off the usual weekly grid. Snap every report to the
    nearest date on a regular 7-day grid so each district has exactly one row per week.
    """
    start = parse_dates(df["start.date"])
    grid = pd.date_range(start.min(), start.max() + pd.Timedelta(days=7), freq="7D")
    nearest = np.abs(start.values[:, None] - grid.values[None, :]).argmin(axis=1)
    df = df.assign(week_start=grid[nearest])
    shift = (start - df["week_start"]).abs().dt.days.max()
    assert shift <= 3, f"A report is {shift} days off the weekly grid"
    assert not df.duplicated(["week_start", "district"]).any(), "Two reports map to the same week"
    return df


def quality_warnings(df: pd.DataFrame) -> list[str]:
    """
    Flag weeks that look like reporting problems rather than real changes:
      - a week identical to the previous one in every district (a copied report), and
      - national total falling below 40% of the previous week (incomplete reports).
    Returns human-readable warnings; nothing is removed automatically.
    """
    wide = df.pivot(index="week_start", columns="district", values="cases").sort_index()
    warnings = []
    same = (wide.diff().abs().sum(axis=1, min_count=1) == 0) & (wide.sum(axis=1) > 0)
    for w in wide.index[same.to_numpy()]:
        warnings.append(f"{w.date()}: identical to the previous week in all districts (copied report?)")
    total = wide.sum(axis=1)
    ratio = total / total.shift(1)
    for w in wide.index[(ratio < 0.4).to_numpy()]:
        warnings.append(f"{w.date()}: national total {total[w]:.0f} is {ratio[w]:.0%} of the previous week")
    return warnings


def zero_runs(df: pd.DataFrame, min_weeks: int = 8, min_median: float = 5) -> pd.DataFrame:
    """
    Long runs of zero-case weeks in districts that normally report cases: these usually mean
    missing reports recorded as 0 (e.g. Monaragala, Aug 2019 - Dec 2020). Reported, not changed.
    """
    rows = []
    for district, g in df.sort_values("week_start").groupby("district"):
        if g.cases.median() < min_median:
            continue
        zero = g.cases.eq(0)
        run_id = zero.ne(zero.shift()).cumsum()
        for _, run in g[zero].groupby(run_id[zero]):
            if len(run) >= min_weeks:
                rows.append({"district": district, "first_week": run.week_start.min().date(),
                             "last_week": run.week_start.max().date(), "weeks": len(run)})
    return pd.DataFrame(rows, columns=["district", "first_week", "last_week", "weeks"])


def main():
    print("Downloading", URL)
    with urllib.request.urlopen(URL, timeout=120) as r:
        raw = r.read()
    tmp = OUT.parent / "_srilanka_weekly_data.rda"
    tmp.write_bytes(raw)
    df = next(iter(pyreadr.read_r(str(tmp)).values()))
    tmp.unlink()

    df = align_weeks(df)
    out = (df[["week_start", "year", "week", "district", "cases"]]
           .rename(columns={"year": "report_year", "week": "report_week"})
           .astype({"report_year": int, "report_week": int, "cases": int})
           .sort_values(["week_start", "district"]))
    out.to_csv(OUT, index=False, date_format="%Y-%m-%d")
    print(f"Saved {len(out):,} rows: {out.week_start.min().date()} -> {out.week_start.max().date()}, "
          f"{out.district.nunique()} districts")

    warnings = quality_warnings(out)
    if warnings:
        print("\nQuality checks flagged these weeks. Review them and list confirmed problems in "
              "data/quality_exclusions.csv:")
        for w in warnings:
            print("  -", w)
    runs = zero_runs(out)
    if len(runs):
        print(f"\n{len(runs)} long runs of zero-case weeks in districts that usually report cases "
              "(probably missing reports; kept as reported, see README > Limitations):")
        print(runs.to_string(index=False))


if __name__ == "__main__":
    main()
