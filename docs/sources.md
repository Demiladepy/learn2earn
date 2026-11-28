# Sources

Every external number in the deck carries its source and year. Fill the access dates from `data/raw/wb_access_log.json` after `python -m src.fetch_wb`.

| Source | What we use | Code / file | Accessed |
|---|---|---|---|
| Organiser case file (OWID format) | Learning-adjusted years of school | `learning_adjusted_years.csv` | |
| Organiser case file (OWID format) | Out-of-school children and youth by level and sex | `out_of_school_children.csv` | |
| Organiser case file (OWID format) | Net enrolment by level and sex; tertiary gross enrolment | `gender_edu_gap.csv` | |
| Organiser case file (OWID format) | Share of population with no or some formal education | `basic_edu_share.csv` | |
| World Bank HCI | Expected years of school | HD.HCI.EYRS | |
| World Bank WDI | Government expenditure per student, primary, % of GDP per capita | SE.XPD.PRIM.PC.ZS | |
| World Bank WDI | Government expenditure per student, secondary, % of GDP per capita | SE.XPD.SECO.PC.ZS | |
| World Bank WDI | GDP per capita, current USD | NY.GDP.PCAP.CD | |
| World Bank WDI | Population of official primary school age | SP.PRM.TOTL.IN | |
| World Bank WDI | Population of official secondary school age | SP.SEC.TOTL.IN | |
| World Bank HCI | Human Capital Index | HD.HCI.OVRL | |

## Where the World Bank series actually come from

The World Bank API blocks automated cloud clients, so `src/fetch_edstats.py` builds the series from two vendored World Bank files, both CC BY 4.0:

- `data/raw/external/edstats_2019.csv.gz`: World Bank EdStats Databank export, last updated 2020-04-21, from https://github.com/gagolews/teaching-data/tree/0a4424b1215b4f979952c3ba9450baaa79471cd2/marek
- `data/raw/external/hci_indicators_wbopendata.csv`, `country_metadata.csv`: from the World Bank's own repository https://github.com/worldbank/LearningPoverty (commit e968f8d)

Spending per student uses the UIS series `UIS.XUNIT.GDPCAP.1.FSGOV` and `UIS.XUNIT.GDPCAP.23.FSGOV` (initial government funding per student, % of GDP per capita), which EdStats carries instead of `SE.XPD.PRIM.PC.ZS` / `SE.XPD.SECO.PC.ZS`.

## Parameters taken from the literature

| Parameter | Value | Source | Status |
|---|---|---|---|
| Return to one year of school (HCI) | 0.08 | Kraay (2018), *Methodology for a World Bank Human Capital Index*, Policy Research Working Paper 8593 | Verified 2026-11-28: HCI uses 8% for all countries and levels, at the low end of the literature (HCI 2020 update; World Bank HCI guide). Sensitivity uses the literature average, 10.1%. |

## Team choices (not from a source; stated on slides)

| Choice | Value | Where |
|---|---|---|
| SDG 4.1 benchmark for secondary net enrolment in 2030 | 90% | `src/config.py` |
| Priority-score weight ranges | see `SCORE_COMPONENTS` | `src/config.py` |
| Uncertainty interval: learning gap | 5% + 1% per year of data age (relative) | `src/m6_certify.py` |
| Uncertainty interval: access gap | 2 pp + 0.5 pp per year of data age | `src/m6_certify.py` |
