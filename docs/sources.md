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

## Parameters taken from the literature

| Parameter | Value | Source | Status |
|---|---|---|---|
| Return to one year of school (HCI) | 0.08 | Kraay (2018), *Methodology for a World Bank Human Capital Index*, Policy Research Working Paper 8593 | **VERIFY against the PDF before the deck uses it** |

## Team choices (not from a source; stated on slides)

| Choice | Value | Where |
|---|---|---|
| SDG 4.1 benchmark for secondary net enrolment in 2030 | 90% | `src/config.py` |
| Priority-score weight ranges | see `SCORE_COMPONENTS` | `src/config.py` |
| Uncertainty interval: learning gap | 5% + 1% per year of data age (relative) | `src/m6_certify.py` |
| Uncertainty interval: access gap | 2 pp + 0.5 pp per year of data age | `src/m6_certify.py` |
