# Model card: M4 secondary enrolment forecast

**Task.** Predict secondary net enrolment rate (mean of girls and boys) in 2030 per country, and classify on/off track against a 90% team benchmark for SDG 4.1.

**Data.** Case file `gender_edu_gap.csv` (UIS via OWID), WDI GDP per capita. Countries only.

**Model.** LightGBM regressor, monotone increasing in current enrolment and GDP per capita. Features: y0, h, trend5, ner_primary0, gpi0, log_gdp0, y0_year. Conformalized quantile regression (CQR, MAPIE) for an 80% interval, calibrated on multi-year-ahead pairs that mimic the forecasting task (origin before a cut-off, target more than 2 years after).

**Validation.** Out-of-time: trained on target years <= 2014, tested on target years > 2016 with origin <= 2014. Train pairs 11201, test pairs 1080.

| Metric | Value |
|---|---|
| MAE, model (pp) | 4.44 |
| MAE, linear-trend baseline (pp) | 7.22 |
| MAE, no-change baseline (pp) | 6.46 |
| 80% interval coverage, raw quantile band | 55% |
| 80% interval coverage, conformalized (CQR) | 75% |
| Mean CQR interval width (pp) | 13.0 |

**Verdict.** The model beats both baselines on held-out years. 

**Drivers (mean |SHAP|, pp).** y0 14.84, h 3.50, ner_primary0 1.43, gpi0 0.72, log_gdp0 0.67, y0_year 0.37, trend5 0.27

**Horizon warning.** The model is trained and tested on forecasts up to 12 years ahead. 103 of 166 countries need a longer horizon to reach 2030 (longest: 20 years), including 37 of the 73 off-track countries. The accuracy and coverage figures above do not cover those forecasts; treat them as indicative.

**Limits.** Sparse yearly coverage; countries with no secondary enrolment observation since 2010 get no forecast. The conformalized interval covers 75% out of time (nominal 80%). Net enrolment does not measure completion or learning. The 90% benchmark is a team choice, not a UN threshold.
