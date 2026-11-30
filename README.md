# LROI: Learning Return on Investment

[![checks](https://github.com/Demiladepy/learn2earn/actions/workflows/checks.yml/badge.svg)](https://github.com/Demiladepy/learn2earn/actions/workflows/checks.yml)

**10Alytics Global Hackathon 2026, Education Track.**

Governments are paying for school years that produce no learning. LROI puts a dollar figure on that waste, shows where the next education dollar earns the biggest return, and proves which countries to invest in first, so ministries of finance and education, and funders, put every dollar, textbook and classroom where it produces the most learning.

Public money should produce measurable learning, and every targeting decision should be provable. We measure where school years stop producing learning (learning-adjusted vs expected years of school), put a dollar value on that waste, forecast who misses the 2030 secondary-enrolment benchmark, sort countries into four types with four different fixes, price what a dollar buys today versus evidence-backed programmes, and use the Z3 solver to **prove** each country's best and worst priority rank for every reasonable weighting and every value within its data uncertainty.

| | |
|---|---|
| **Judge brief (one page)** | [SUBMISSION.md](SUBMISSION.md): every rubric criterion and every brief ask, with evidence |
| Live decision tool | https://team-oyster-lroi.streamlit.app |
| Impact assessment | [docs/impact_assessment.md](docs/impact_assessment.md) |
| Pitch deck | 12-slide PDF, submitted on the portal |
| Research paper | [paper/lroi_paper.pdf](paper/lroi_paper.pdf) (6 pages; LaTeX source alongside) |
| Demo video | [demo.mp4](demo.mp4) |
| Team | **Team Oyster**: Demilade Ayeku, Noah Folakemi Oyebola, Ayooluwa Osisanwo |

## A 60-second tour for judges

| If you judge... | Look at | What you will find |
|---|---|---|
| **Data** | [`docs/datasheet.md`](docs/datasheet.md), [`notebooks/01_audit.ipynb`](notebooks/01_audit.ipynb) | Real World Bank data joined to the case files and cross-checked: the case-file learning data reproduce the World Bank formula for all 173 countries. Every source, commit and cleaning rule is logged. |
| **Product** | [the live app](https://team-oyster-lroi.streamlit.app) | A story tab with six findings, then one question per tab: where to act first, a country profile, a scenario lab. Works on a phone. |
| **Engineering** | [`run_all.py`](run_all.py), [`tests/`](tests), [`check_claims.py`](check_claims.py) | One command rebuilds every number from raw files in under five minutes; solver property tests and a claim checker run on every push (badge above). |
| **Research** | [the paper](paper/lroi_paper.pdf) | Methods, validation against two baselines, calibrated intervals, a proof sketch for the ranking, and 20 cited sources. |

## How it answers the brief

| The brief asks us to | Our answer | Where |
|---|---|---|
| Analyse access, learning quality, out-of-school populations, gender parity | Audited country panel of all four case files | `src/m1_panel.py`, `docs/datasheet.md` |
| Minimise educational resource waste (SDG 12) | Learning waste ledger in school years and USD | `src/m2_ledger.py` |
| Optimise primary-to-secondary retention | Transition gap by sex, gender parity, out-of-school rates | `src/m3_retention.py` |
| Pinpoint where sustainability curricula and reusable materials have most impact | Access x learning typology mapped to interventions, plus certified ranking | `src/m5_typology.py`, `src/m6_certify.py` |
| Predictive models or decision-support tools | LightGBM 2030 forecast with model card; Streamlit decision tool | `src/m4_forecast.py`, `app/app.py` |

## Data

| Source | What | Provenance |
|---|---|---|
| Organiser case files (Our World in Data format) | LAYS; out-of-school children by sex; net enrolment by level and sex; attainment shares | `data/raw/*.csv` |
| World Bank EdStats export (last updated 2020-04-21) | HCI 2017 (EYRS, test scores by sex), GDP per capita, school-age population, UIS government funding per primary and secondary student | public mirror [gagolews/teaching-data@0a4424b](https://github.com/gagolews/teaching-data/tree/0a4424b1215b4f979952c3ba9450baaa79471cd2/marek) |
| World Bank Human Capital Index 2020 + country metadata | EYRS, LAYS, test scores by sex (2020); region and income group | [worldbank/LearningPoverty@e968f8d](https://github.com/worldbank/LearningPoverty/tree/e968f8d76929f8ffd21733d4d3a18f14d94e9e71/01_data/011_rawdata/hosted_in_repo) |

Cross-source check: the case-file LAYS equals the World Bank's EYRS x HLO / 625 to within rounding for every country, so the files can be joined (`lays_check_*` in `metrics.json`).

## Pipeline

```
4 case CSVs + World Bank series
        -> M1 audit and clean panel (iso3, year; countries only)
        -> M2 ledger | M3 retention | M4 forecast | M5 typology | M7 economic cost
        -> M6 certified targeting (Z3 proof of the top-k)
        -> M8 decision tool | M9 claim checker -> deck
```

Every headline number is written once to `results/metrics.json` (`name, value, unit, source, method`). The deck reads numbers only through generated LaTeX macros in `results/metrics.tex`, and `check_claims.py` fails if any number in the deck does not trace back to that file.

## Run it

Requires Python 3.10+.

```bash
git clone https://github.com/Demiladepy/learn2earn && cd learn2earn
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-pipeline.txt   # app only: requirements.txt
```

1. Put the four case files in `data/raw/`:
   `learning_adjusted_years.csv`, `out_of_school_children.csv`, `gender_edu_gap.csv`, `basic_edu_share.csv`.
2. Build the World Bank series from the vendored extracts in `data/raw/external/` (no network needed):
   ```bash
   python -m src.fetch_edstats
   ```
   This writes `data/raw/wb_<CODE>.csv` from the World Bank EdStats export (2010-2019) and HCI 2020, and logs provenance.
   With internet access, `python -m src.fetch_wb` pulls the same series live from the World Bank API instead.
3. Run the pipeline (about 30 seconds):
   ```bash
   python run_all.py
   ```
4. Open the decision tool:
   ```bash
   streamlit run app/app.py
   ```
5. Notebooks `notebooks/01_audit` to `07_verify` walk through each module in order.
6. Tests (property tests of the Z3 decision procedure against sampling and an LP solver):
   ```bash
   python -m pytest tests -q
   ```
7. Claim check before submitting the deck or paper (fails on any number not in `results/metrics.json`):
   ```bash
   python check_claims.py paper/lroi_paper.tex
   ```

To test the pipeline without the real data: `python -m tests.make_fixtures /tmp/fx && python run_all.py --raw-dir /tmp/fx`. The fixture is synthetic; the app shows a warning banner when it is loaded.

## Deploy (Streamlit Community Cloud, about 3 minutes)

The app reads only committed outputs (`data/processed/`, `results/`, `docs/`), so no pipeline run, data download or secret is needed at deploy time.

1. Sign in at https://share.streamlit.io with the GitHub account that owns this repo.
2. **Create app** -> **Deploy a public app from GitHub**.
3. Repository `Demiladepy/learn2earn`, branch `main`, main file path `app/app.py`.
4. **App URL**: set the subdomain to `team-oyster-lroi` (the deck and paper link to https://team-oyster-lroi.streamlit.app). If it is taken, pick another and update the links.
5. **Advanced settings** -> Python 3.12 or 3.13. Deploy. `requirements.txt` holds only the app's pinned dependencies (tested in a clean environment).

To refresh numbers after changing the analysis: `python run_all.py`, commit `data/processed/`, `results/` and `docs/`, push; the app redeploys automatically.

## Repo layout

```
data/raw/          case CSVs + World Bank downloads (never edited)
data/processed/    panel, ledger, retention, forecast, typology, econ, certified (.parquet)
notebooks/         01_audit ... 07_verify
src/               one module per pipeline step, plus shared config, metrics and plotting
app/               Streamlit decision tool (deploys from requirements.txt)
paper/             research paper (LaTeX + PDF)
demo.mp4           2-minute captioned walkthrough of the app
results/           metrics.json, metrics.tex, certified_rank.json, figures/*.pdf|png
docs/              datasheet.md, model_card.md, proof_report.md, sources.md
check_claims.py    deck number checker
```

## Methods in one line each

- **Ledger.** Waste share = 1 - LAYS/EYRS; waste in USD = waste share x annual public spend on enrolled primary and secondary students (spend per student = % of GDP per capita x GDP per capita).
- **Forecast.** LightGBM on (country, origin year, horizon) pairs, monotone in current enrolment and GDP; out-of-time validation against a per-country linear trend; conformalized quantile regression (MAPIE) gives calibrated 80% intervals.
- **Typology.** Median splits on access gap (100 - secondary net enrolment) and learning gap.
- **Certified targeting.** Priority score is a weighted sum of four components. Weights may sit anywhere in stated ranges; each component may sit anywhere in an interval (learning-data age, conformal forecast intervals, CV+ conformal imputation for countries with no enrolment data). Z3 decides exactly whether each country can fall out of or enter the top k, and binary search gives every country a proven best and worst rank. See `docs/proof_report.md`.
- **Economic cost.** One cited conversion inside the Human Capital Index framework: productivity shortfall = 1 - exp(-r x lost years).

## Tools used (disclosure)

Python, pandas, NumPy, scikit-learn, LightGBM, MAPIE (conformal prediction), Z3 (z3-solver), matplotlib, Plotly, Streamlit, Jupyter, LaTeX (Beamer, BibTeX), Git and GitHub. Claude Code (Anthropic) assisted with writing pipeline code. Data: organiser case files (Our World in Data format) and World Bank WDI and HCI.
