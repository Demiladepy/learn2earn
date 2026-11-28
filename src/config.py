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

# M7: Human Capital Index conversion. Each additional year of school is
# associated with ~8% higher earnings (Kraay 2018, HCI methodology note).
# VERIFY against the HCI methodology PDF before the deck uses it.
RETURN_PER_YEAR = 0.08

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
