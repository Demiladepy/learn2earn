# LROI: Learning Return on Investment

**10Alytics Global Hackathon 2026, Education Track.**

We turn global education data into a ranked, provably robust plan of where to cut learning waste first, so ministries and funders put every dollar, textbook and classroom where it produces the most learning.

Public money should produce measurable learning, and every targeting decision should be provable. We measure where school years stop producing learning (learning-adjusted vs expected years of school), put a dollar value on that waste, forecast who misses the 2030 secondary-enrolment benchmark, sort countries into four types with four different fixes, and use the Z3 solver to **prove** which countries belong in the top priority list for every reasonable weighting and every value within each country's data uncertainty.

| | |
|---|---|
| Live decision tool | `APP_URL` |
| Pitch deck | 12-slide PDF, submitted on the portal |
| Team | TEAM NAME: Demilade (data and story), Teammate A (ML and analysis), Teammate B (AI systems and product) |

## How it answers the brief

| The brief asks us to | Our answer | Where |
|---|---|---|
| Analyse access, learning quality, out-of-school populations, gender parity | Audited country panel of all four case files | `src/m1_panel.py`, `docs/datasheet.md` |
| Minimise educational resource waste (SDG 12) | Learning waste ledger in school years and USD | `src/m2_ledger.py` |
| Optimise primary-to-secondary retention | Transition gap by sex, gender parity, out-of-school rates | `src/m3_retention.py` |
| Pinpoint where sustainability curricula and reusable materials have most impact | Access x learning typology mapped to interventions, plus certified ranking | `src/m5_typology.py`, `src/m6_certify.py` |
| Predictive models or decision-support tools | LightGBM 2030 forecast with model card; Streamlit decision tool | `src/m4_forecast.py`, `app/app.py` |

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
git clone REPO_URL && cd lroi
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

1. Put the four case files in `data/raw/`:
   `learning_adjusted_years.csv`, `out_of_school_children.csv`, `gender_edu_gap.csv`, `basic_edu_share.csv`.
2. Download the World Bank series:
   ```bash
   python -m src.fetch_wb
   ```
   If the API is unreachable, download each indicator's CSV from `https://data.worldbank.org/indicator/<CODE>` and drop the `API_<CODE>_DS2_en_csv_*.csv` file into `data/raw/`. Codes: `HD.HCI.EYRS`, `SE.XPD.PRIM.PC.ZS`, `SE.XPD.SECO.PC.ZS`, `NY.GDP.PCAP.CD`, `SP.PRM.TOTL.IN`, `SP.SEC.TOTL.IN`, `HD.HCI.OVRL`.
3. Run the pipeline (about 30 seconds):
   ```bash
   python run_all.py
   ```
4. Open the decision tool:
   ```bash
   streamlit run app/app.py
   ```
5. Notebooks `notebooks/01_audit` to `07_verify` walk through each module in order.

To test the pipeline without the real data: `python -m tests.make_fixtures /tmp/fx && python run_all.py --raw-dir /tmp/fx`. The fixture is synthetic; the app shows a warning banner when it is loaded.

## Deploy (Streamlit Community Cloud)

1. Run `python run_all.py` locally on the real data and commit `data/processed/` and `results/` (the app reads only these).
2. On share.streamlit.io: New app, pick this repo, branch `main`, main file `app/app.py`.
3. Python dependencies install from `requirements.txt`. No secrets are needed.

## Repo layout

```
data/raw/          case CSVs + World Bank downloads (never edited)
data/processed/    panel, ledger, retention, forecast, typology, econ, certified (.parquet)
notebooks/         01_audit ... 07_verify
src/               one module per pipeline step, plus shared config, metrics and plotting
app/               Streamlit decision tool
results/           metrics.json, metrics.tex, certified_rank.json, figures/*.pdf|png
docs/              datasheet.md, model_card.md, proof_report.md, sources.md
check_claims.py    deck number checker
```

## Methods in one line each

- **Ledger.** Waste share = 1 - LAYS/EYRS; waste in USD = waste share x annual public spend on enrolled primary and secondary students (spend per student = % of GDP per capita x GDP per capita).
- **Forecast.** LightGBM on (country, origin year, horizon) pairs, monotone in current enrolment and GDP; out-of-time validation against a per-country linear trend; quantile models give an 80% interval.
- **Typology.** Median splits on access gap (100 - secondary net enrolment) and learning gap.
- **Certified targeting.** Priority score is a weighted sum of four components. Weights may sit anywhere in stated ranges; each component may sit anywhere in an interval set by data age, missing values and model intervals. Z3 decides, exactly, whether each country can fall out of or enter the top k. See `docs/proof_report.md`.
- **Economic cost.** One cited conversion inside the Human Capital Index framework: productivity shortfall = 1 - exp(-r x lost years).

## Tools used (disclosure)

Python, pandas, NumPy, scikit-learn, LightGBM, Z3 (z3-solver), matplotlib, Plotly, Streamlit, Jupyter, LaTeX Beamer, Git and GitHub. Claude Code (Anthropic) assisted with writing pipeline code. Data: organiser case files (Our World in Data format) and World Bank WDI and HCI.
