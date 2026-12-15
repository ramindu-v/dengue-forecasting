# Dengue Early Warning — Sri Lanka

**Weekly dengue forecasts for all 26 health districts of Sri Lanka, 1–4 weeks ahead, with calibrated
prediction ranges and outbreak alerts.** Built on nearly 20 years of official Ministry of Health surveillance
data (Dec 2006 – Aug 2026) and NASA weather data, evaluated with an honest time-based backtest, and presented
in an interactive Streamlit dashboard.

On the 2022–2025 backtest the model's error is **5–14% lower than a naive "same as this week" forecast**,
with the gain growing with the horizon.

<p align="center">
  <a href="https://sri-lanka-dengue-intelligence.streamlit.app"><img src="https://img.shields.io/badge/Live%20demo-Open%20the%20dashboard-2DD4BF?style=for-the-badge&logo=streamlit&logoColor=white&labelColor=0E1729" alt="Live demo: open the dashboard"></a>
</p>

<p align="center">
  <sub>Hosted free on <a href="https://streamlit.io/cloud">Streamlit Community Cloud</a>. If nobody has opened it for a while
  the app goes to sleep: click the wake-up button and give it about a minute to start.<br>
  Data runs to the week of 8 Aug 2026, so its forecasts are a past outlook, not a current one (see <a href="#limitations">Limitations</a>).</sub>
</p>

![Overview page](images/app_overview.png)

---

## Contents
[Why](#why) · [Dashboard](#the-dashboard) · [Data](#data) · [Method](#method) · [Results](#results-honest-backtest-20222025) ·
[Limitations](#limitations) · [Architecture](#architecture) · [Run it](#run-it) · [Reproducibility](#reproducibility) ·
[Sources & citations](#sources-and-citations)

## Why

Dengue is Sri Lanka's biggest mosquito-borne disease. In 2017 the country had a record epidemic of about
**175,000 reported cases**, about three times a normal year, and 2026 brought another large wave
(over 89,000 cases by early August).
A few weeks' warning lets health teams plan clean-up campaigns, vector control and hospital capacity before
cases peak.

## The dashboard

Ten pages, grouped in the sidebar:

| Section | Page | What it shows |
|---|---|---|
| Situation | **Overview** | Latest national week, alert counts, national trend vs the usual range, priority districts |
| | **National situation** | National weekly cases against the national endemic channel, cases per year, where cases are concentrated |
| | **District analysis** | One district: history, usual range, 1–4 week forecast with 80% range, rainfall, model accuracy there |
| | **Historical trends** | District × year heatmap, seasonal profile (two monsoon peaks), annual totals |
| Outlook | **Forecasts** | Every district's forecast and calibrated range for a chosen horizon, sortable table, CSV download |
| | **Outbreak risk** | Risk map and ranked district list with alert levels, and how reliable the alerts were |
| | **Weather & climate** | How long after rain cases rise, whether weather improves forecasts, rainfall vs cases per district |
| Model | **Model performance** | Error by horizon and year vs baselines, per-district gain, alert accuracy, forecast-vs-reality explorer, 2026 out-of-sample check |
| | **Uncertainty & explanations** | Interval coverage before/after calibration, interval width, bias, feature importance |
| | **Methods & data** | Sources, method summary, excluded weeks with reasons |

The dashboard reads the files in `outputs/`, so it starts instantly and never trains anything. If the
outputs are missing it says how to create them; if the surveillance data is old it says so on every
forecast page rather than presenting past weeks as a current outlook.

| District analysis | Outbreak risk |
|---|---|
| ![District analysis](images/app_district.png) | ![Outbreak risk](images/app_risk.png) |

| Model performance | Uncertainty |
|---|---|
| ![Model performance](images/app_performance.png) | ![Uncertainty](images/app_uncertainty.png) |

<details><summary>On a phone (390 px wide)</summary>

<img src="images/app_mobile_overview.png" alt="Overview on a phone" width="300">

</details>

Screenshots are taken from the running app with the outputs in this repo (data to the week of 8 Aug 2026).

## Data

| Source | What | Coverage |
|---|---|---|
| Epidemiology Unit, Ministry of Health, Sri Lanka: *Weekly Epidemiological Reports*, compiled in the [`denguedatahub`](https://github.com/thiyangt/denguedatahub) R package (Dr. Thiyanga S. Talagala) | Weekly reported dengue cases per district | 23 Dec 2006 – 8 Aug 2026, 26 districts, 26,650 district-weeks |
| [NASA POWER](https://power.larc.nasa.gov/) daily API (Agroclimatology community) | Daily precipitation (PRECTOTCORR), 2 m temperature (T2M), 2 m relative humidity (RH2M) at one point per district | Dec 2006 – Dec 2026 |

**Data quality.** `fetch_dengue.py` runs automatic checks after each download and prints weeks that look
like reporting problems (a week identical to the previous one in every district; the national total
collapsing below 40% of the previous week). Confirmed problems are listed with a reason in
[`data/quality_exclusions.csv`](data/quality_exclusions.csv). In the source update of 8 November 2026 (denguedatahub commit `6fd04ff`, the version used here), the last
four weeks (15 Aug – 5 Sep 2026) were excluded: the national total fell to 39% of the previous week and
never recovered (Gampaha 567 → 48, Kandy 288 → 10), and the final week had implausible values (Matale 139,
Kilinochchi 101 vs Colombo 11). Earlier quirks, such as one-week dips around the April New Year holidays,
are kept as reported: cleaning them made forecasts worse, because a dip predicts a catch-up spike the next
week. A single missing district-week (Puttalam) is interpolated.

![Weekly cases](images/national_trend.png)

Dengue has **two seasons a year**: cases are highest in June–August, after the south-west monsoon rains
(May–September), and in December–February, during the north-east monsoon:

![Seasonality](images/seasonality.png)

## Method

- **Problem framing:** at week *t* (the latest reported week), forecast week *t + h* for h = 1–4 with
  **one model per horizon** (direct strategy).
- **One global LightGBM model** per horizon for all 26 districts, so small districts learn from big ones.
- **Target = change in log(1 + cases)** from this week. Tree models can't predict above values seen in
  training, so predicting the *change* lets them follow record epidemics.
- **Features (only data available at forecast time):** last 8 weeks, rolling means (4–26 weeks),
  volatility, trend, the same season last year, the national level and trend, week of year, and rainfall,
  temperature and humidity 0–3, 4–7 and 8–11 weeks earlier. A unit test checks that changing future data
  never changes the features.
- **Prediction ranges:** quantile models (10% and 90%) give an 80% range. The raw ranges were
  over-confident, so they are stretched around the forecast on the log scale by a factor chosen on the
  **2019–2021 validation years** to reach 80% coverage (a split-conformal-style correction), then applied
  unchanged to the test years and live forecasts.
- **Alerts:** the epidemiological **endemic channel**. For each district and week, the *usual level* and
  *upper level* are the median and 75th percentile of the same 5-week window in each of the previous 5 years.
  - *Elevated:* the forecast, nudged towards the top of its range by a setting chosen on 2019–2021, is above
    the upper level. The setting is picked from a smoothed validation F1 curve, so small model changes don't
    flip it.
  - *High:* the central forecast is at least 1.5× the upper level (and at least 10 cases above it).
- **Evaluation:** expanding-window backtest. For each test year the models are trained only on rows whose
  target week falls before 1 January of that year, then forecast every week of it. Nothing is tuned on the
  test years.

## Results: honest backtest 2022–2025

| Weeks ahead | **Model MAE** | Naive (same as this week) | Avg of last 4 weeks | Same week last year | Lower error than naive |
|---|---|---|---|---|---|
| 1 | **11.71** | 12.37 | 13.31 | 29.20 | 5.3% |
| 2 | **13.10** | 14.18 | 15.41 | 29.20 | 7.6% |
| 3 | **14.50** | 16.58 | 17.32 | 29.20 | 12.5% |
| 4 | **15.75** | 18.35 | 19.09 | 29.20 | 14.2% |

*MAE = mean absolute error in cases per district per week.* The model beats naive in every test year
(2022: 12.4 vs 13.5, 2023: 22.5 vs 23.5, 2024: 10.1 vs 13.6, 2025: 10.1 vs 10.9; all horizons together),
including the sudden 2023 surge, and at 4 weeks ahead it beats naive in all 26 districts.

> **Correction note (Dec 2026).** The first version reported gains of 5.1 / 7.2 / 12.3 / 14.2%. Training
> was not bit-for-bit repeatable (multi-threaded LightGBM), so re-runs varied slightly. Training is now
> deterministic and the numbers above are reproduced exactly by `python train.py`. The headline,
> 5–14% lower error than naive, is unchanged.

**Prediction ranges.** Raw 10–90% quantile ranges contained the real value **74.5%** of the time; after
calibration on 2019–2021 they contain **82.4%** (81.5–83.4% by horizon). Coverage is lower in the surge years
2022–23 (77%) than in 2024–25 (87–88%). Point forecasts are slightly low on average (−3.6 to −6.1 cases per
district-week), as expected when a log-scale forecast is converted back: it is a median-type forecast, which
is what minimises absolute error.

**Does weather help?** Yes, for longer horizons, as the biology predicts:

| Weeks ahead | Without weather | With weather | Gain |
|---|---|---|---|
| 1 | 11.73 | 11.71 | 0.2% |
| 2 | 13.23 | 13.10 | 1.0% |
| 3 | 15.07 | 14.50 | 3.8% |
| 4 | 16.33 | 15.75 | 3.6% |

After removing each district's usual seasonal pattern from both rainfall and cases, rain is most strongly
linked to cases **9 weeks later** (pooled correlation r = 0.068; 0.060 at 8 weeks). The link is weak week to
week, which is why weather adds only a few percent of accuracy:

![Rain lag](images/rain_lag.png)

**Outbreak alerts** (will a district go above its usual upper level?):

| Weeks ahead | Model F1 | Naive F1 | Model recall | Naive recall | "High" alerts that came true |
|---|---|---|---|---|---|
| 1 | **0.711** | 0.695 | **0.742** | 0.697 | 93% (n = 474) |
| 2 | **0.694** | 0.667 | **0.772** | 0.672 | 90% (n = 427) |
| 3 | **0.663** | 0.637 | **0.694** | 0.646 | 89% (n = 409) |
| 4 | 0.624 | **0.625** | 0.601 | **0.637** | 86% (n = 347) |

Alerts beat the naive approach 1–3 weeks ahead and are on par 4 weeks ahead. About 31% of district-weeks
are above the upper level, so these are not rare events. A "High" alert means cases really were above the
upper level 86–93% of the time.

**Out-of-sample check, 2026 so far** (not part of the headline). Trained only on data before 2026 and run on
the first 32 weeks of a very large epidemic year, the model's error was **10–25% lower than naive**
(1–4 weeks ahead) and the calibrated ranges covered 76% of outcomes. Errors are larger in absolute terms
because case counts were much higher.

Two backtest examples, 4 weeks ahead, with the calibrated 80% ranges (the same district-years as the first
version of this project). In Kandy 2024 the model clearly beats naive; in Colombo 2023 it is about level with
naive (error 111 vs 109 cases a week). 2023 was the hardest test year for every method; over all four test years
Colombo's 4-week error is 58 vs 67 for naive:

![Forecast vs actual](images/forecast_vs_actual.png)

**What I learned**
- *"Same as this week" is a strong baseline* for weekly epidemics. The model's gain grows with the horizon
  (5% → 14%), because seasonality, longer trends and rainfall matter more further ahead.
- *Weather only helps where biology says it should:* almost no gain one week ahead, about 4% three to four
  weeks ahead, since rain → mosquito breeding → infections takes weeks.
- *Data cleaning isn't always better:* one-week reporting drops look like errors, but cleaning them made
  forecasts worse. Unrecovered drops at the end of the series are different: they are incomplete reports
  and can't be used as a forecast origin.
- *Check your intervals:* the raw quantile ranges were over-confident; a one-number calibration on validation
  years fixed most of it without touching the point forecasts.
- *Make training deterministic before you report numbers to one decimal.*

## Limitations

- Reported cases are not infections: testing, care-seeking and reporting delays all matter, especially in
  the most recent weeks.
- Sudden surges can't be foreseen before they start; the model reacts within a week or two.
- **Some zeros are probably missing reports.** The source has long runs of zero-case weeks in districts
  that normally report cases: Monaragala for 74 weeks (Aug 2019 – Dec 2020), the northern districts in
  2006–2010, and several districts at once in April–July 2012. `fetch_dengue.py` lists them
  (`zero_runs`). They are kept as reported because they fall in the training years, not the 2022–2025 test
  years; treating them as missing is the obvious next modelling experiment.
- One weather point per district stands in for the whole district.
- Calibrated ranges still cover less than 80% in surge years.
- The endemic channel uses the previous 5 years, so it shifts after very large epidemics.
- Surveillance data in this repo ends on 8 Aug 2026, so the "latest" forecasts are already in the past;
  re-run the pipeline when new reports are published.
- This is a portfolio project, **not** an official public-health tool.

## Architecture

```
            fetch_dengue.py ──► data/dengue_weekly.csv ─┐   data/quality_exclusions.csv
            fetch_weather.py ─► data/weather_daily.csv ─┤          │
                                                        ▼          ▼
 dengue.py  (loading · features · models · backtest · calibration · endemic channel · alerts)
                                                        │
 train.py   validation 2019–21 ─► test backtest 2022–25 ─► 2026 check ─► final models
                                                        │
                                     outputs/*.csv, metrics.json, models/*.pkl
                                                        │
 app.py + dashboard/  (data.py · theme.py · charts.py · ui.py · pages.py)  ──► Streamlit
```

```
├── app.py                   # Streamlit entry point: navigation, sidebar, error state
├── dashboard/
│   ├── data.py              # load + validate outputs, derived tables (no Streamlit; unit-tested)
│   ├── theme.py             # design tokens, CSS, Plotly template, colour-blind-checked alert palette
│   ├── charts.py            # every Plotly figure (no Streamlit; unit-tested)
│   ├── ui.py                # cards, KPI tiles, badges, banners, cached loading
│   └── pages.py             # the ten pages
├── dengue.py                # core modelling logic shared by training, app, notebook and tests
├── train.py                 # full pipeline -> outputs/ and models/
├── fetch_dengue.py          # downloads case data + quality checks
├── fetch_weather.py         # downloads NASA POWER weather per district
├── make_figures.py          # the static README charts, in the dashboard's style, from outputs/
├── Dengue_Forecasting.ipynb # analysis notebook: EDA, data quality, backtest, alerts, conclusions
├── data/                    # dengue_weekly.csv, weather_daily.csv, district_coords.csv, quality_exclusions.csv
├── outputs/                 # backtest.csv, live_check.csv, metrics.json, forecast_latest.csv, ...
├── models/                  # final LightGBM models (one file per horizon, with calibration settings)
├── images/                  # figures and screenshots for this README
└── tests/                   # 56 tests: leakage, baselines, calibration, alerts, outputs, charts, pages, README figures
```

## Run it

To just use the dashboard, open the [live demo](https://sri-lanka-dengue-intelligence.streamlit.app)
(Streamlit Community Cloud; it may take about a minute to wake up). To run it yourself, use Python 3.11.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py        # the dashboard (uses the outputs already in the repo)
pytest                      # run the tests
```

To refresh the data and retrain (about 5 minutes):

```bash
python fetch_dengue.py      # latest case data; review any quality warnings it prints
python fetch_weather.py     # NASA POWER weather up to today (~1 min)
python train.py             # validation, backtest, 2026 check, final models -> outputs/
python make_figures.py      # README charts from the new outputs -> images/
```

`python train.py --fast` skips the slower with/without-weather comparison. Run `make_figures.py` after the
notebook too: the notebook saves its own light-theme versions of the same four image files.

## Reproducibility

- All dependency versions are pinned in `requirements.txt`; LightGBM runs with a fixed seed and
  `deterministic=True`, so `train.py` reproduces `outputs/metrics.json` exactly on the same data.
- Every tuning choice (interval calibration, alert setting) uses only the 2019–2021 validation years.
- Tests recompute the headline metrics from the saved forecasts, so the README, dashboard and outputs
  can't silently drift apart. CI runs the full test suite on every push.

## Sources and citations

- Epidemiology Unit, Ministry of Health, Sri Lanka. *Weekly Epidemiological Report* (district-level dengue
  surveillance). https://www.epid.gov.lk
- Talagala, T. S. *denguedatahub: Data Hub for Dengue Data* (R package).
  https://github.com/thiyangt/denguedatahub
- NASA POWER Project. *Prediction Of Worldwide Energy Resources*, NASA Langley Research Center (LaRC), daily
  point API, accessed December 2026. https://power.larc.nasa.gov/ — "These data were obtained from the NASA
  Langley Research Center (LaRC) POWER Project funded through the NASA Earth Science/Applied Science Program."
- Ke, G. et al. (2017). *LightGBM: A Highly Efficient Gradient Boosting Decision Tree.* NeurIPS.
- Bortman, M. (1999). *Elaboración de corredores o canales endémicos mediante planillas de cálculo.*
  Revista Panamericana de Salud Pública 5(1). (The endemic-channel method.)

## Licence

Code: [MIT](LICENSE). Data belongs to its sources above and is redistributed here for research and
education with attribution.

## Tech stack

Python · pandas · NumPy · LightGBM (incl. quantile regression) · Plotly · Streamlit · Matplotlib / Seaborn ·
pytest · GitHub Actions
