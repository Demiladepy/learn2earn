"""Shared paths, indicator codes and team-chosen parameters.

Every parameter that changes a headline number lives here, so the deck,
the app and the claim checker all read the same value.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"
DOCS = ROOT / "docs"
STYLE = ROOT / "src" / "lroi.mplstyle"

# Case files supplied by the organisers (OWID style: Entity, Code, Year, ...)
CASE_FILES = {
    "lays": "learning_adjusted_years.csv",
    "oos": "out_of_school_children.csv",
    "gender": "gender_edu_gap.csv",
    "basic": "basic_edu_share.csv",
}

# World Bank WDI / HCI series (plan p.6). Verify each code on download.
WB_SERIES = {
    "HD.HCI.EYRS": "eyrs",            # Expected years of school
    "SE.XPD.PRIM.PC.ZS": "xpd_prim",  # Gov. spend per primary student, % GDP per capita
    "SE.XPD.SECO.PC.ZS": "xpd_seco",  # Gov. spend per secondary student, % GDP per capita
    "NY.GDP.PCAP.CD": "gdp_pc",       # GDP per capita, current USD
    "SP.PRM.TOTL.IN": "pop_prim",     # Population of official primary school age
    "SP.SEC.TOTL.IN": "pop_seco",     # Population of official secondary school age
    "HD.HCI.OVRL": "hci",             # Human Capital Index
    # UIS equivalents of the spend-per-student series (EdStats ships these instead of SE.XPD.*.PC.ZS)
    "UIS.XUNIT.GDPCAP.1.FSGOV": "xpd_prim",   # Initial gov. funding per primary student, % GDP per capita
    "UIS.XUNIT.GDPCAP.23.FSGOV": "xpd_seco",  # Initial gov. funding per secondary student, % GDP per capita
    # Extra depth: HCI components by sex, for a gendered learning gap and a LAYS consistency check
    "HD.HCI.EYRS.FE": "eyrs_f", "HD.HCI.EYRS.MA": "eyrs_m",
    "HD.HCI.HLOS": "hlo", "HD.HCI.HLOS.FE": "hlo_f", "HD.HCI.HLOS.MA": "hlo_m",
}
# EdStats extract (World Bank Databank export, last updated 2020-04-21), vendored from a public repo
EDSTATS_FILE = RAW / "external" / "edstats_2019.csv.gz"
HCI2020_FILE = RAW / "external" / "hci_indicators_wbopendata.csv"
COUNTRY_META_FILE = RAW / "external" / "country_metadata.csv"
LP_PROVENANCE = {
    "publisher": "World Bank, Human Capital Index 2020 (WDI), as hosted by the World Bank LearningPoverty repository",
    "retrieved_from": "https://github.com/worldbank/LearningPoverty/tree/e968f8d76929f8ffd21733d4d3a18f14d94e9e71/01_data/011_rawdata/hosted_in_repo",
    "license": "World Bank data: CC BY 4.0",
}
EDSTATS_PROVENANCE = {
    "publisher": "World Bank, Education Statistics (EdStats) via Databank; export last updated 2020-04-21",
    "retrieved_from": "https://github.com/gagolews/teaching-data/blob/0a4424b1215b4f979952c3ba9450baaa79471cd2/marek/edstats_2019.csv.gz",
    "license": "World Bank data: CC BY 4.0",
}

# Placeholder rows: OWID long-run files carry stub years (1820 ...).
MIN_YEAR = 1970
# Gross ratios can exceed 100; net rates should not. Flag, never silently clip.
NET_RATE_MAX = 100.0

# Spending: use the latest value no older than this many years before the LAYS year.
MAX_DATA_AGE = 8

# M4: SDG 4.1 on/off-track threshold for secondary net enrolment in 2030.
# Team-chosen benchmark, stated on the slide. Not an official UN cut-off.
SDG_SECONDARY_NER_TARGET = 90.0
FORECAST_YEAR = 2030

# M7: Human Capital Index conversion. The HCI uses a return of 8% per year of school for all
# countries and levels, deliberately at the low end of the literature (Kraay 2018; HCI 2020 update).
# Verified 2026-11-28. Sensitivity: the literature's average return, 10.1% (World Bank HCI guide).
RETURN_PER_YEAR = 0.08
RETURN_PER_YEAR_SENSITIVITY = 0.101

# M6: priority score components and weight ranges (weights sum to 1).
# Ranges encode that the team does not claim one "right" weighting;
# the Z3 proof must hold for every weighting inside these ranges.
# Absolute USD waste is NOT a component: it is dominated by high-spending rich
# countries, which is a finding for the ledger slide, not a targeting signal.
SCORE_COMPONENTS = {
    "children_scale": (0.20, 0.40),    # log school-age population x waste share (how many children)
    "learning_gap": (0.15, 0.35),      # 1 - LAYS/EYRS
    "access_gap": (0.15, 0.35),        # 100 - secondary NER, scaled
    "forecast_miss": (0.10, 0.30),     # distance below SDG target in 2030
}
TOP_K = 10
