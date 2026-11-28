"""SYNTHETIC test data. Never used for findings, never written to data/raw.

Mimics the shape and known traps of the case files (aggregates, placeholder
1820 rows, gross ratios over 100%) so the pipeline can be tested end to end
before the real files arrive.

    python -m tests.make_fixtures /path/to/fixture_dir
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
ISO = ["NGA", "GHA", "KEN", "ETH", "IND", "PAK", "BGD", "BRA", "MEX", "IDN", "PHL", "EGY", "TZA", "UGA",
       "COD", "NER", "MLI", "TCD", "SEN", "ZAF", "VNM", "PER", "COL", "MAR", "DZA", "NPL", "KHM", "LAO",
       "MOZ", "MWI", "ZMB", "RWA", "BFA", "GIN", "CMR", "CIV", "SDN", "YEM", "AFG", "HTI", "GBR", "FRA",
       "DEU", "JPN", "KOR", "USA", "CAN", "AUS", "POL", "CHL"]
AGG = [("Africa", None), ("Asia", None), ("Arab World (WB)", None), ("World", "OWID_WRL")]


def country_params():
    out = {}
    for i, c in enumerate(ISO):
        rich = i >= 40
        base = rng.uniform(85, 99) if rich else rng.uniform(25, 85)
        out[c] = dict(rich=rich, ner_s=base, eyrs=rng.uniform(12.5, 14) if rich else rng.uniform(5, 12),
                      q=rng.uniform(0.75, 0.9) if rich else rng.uniform(0.4, 0.8), gdp=rng.uniform(25e3, 60e3) if rich else rng.uniform(500, 9e3))
    return out


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    P = country_params()
    years = list(range(2000, 2023))
    # LAYS
    rows = []
    for c, p in P.items():
        for y in [2010, 2017, 2018, 2020]:
            rows.append((c, c, y, round(p["eyrs"] * p["q"] + rng.normal(0, .2), 2)))
    for n, code in AGG:
        rows.append((n, code, 2020, 7.0))
    pd.DataFrame(rows, columns=["Entity", "Code", "Year", "Learning-Adjusted Years of School"]).to_csv(out / "learning_adjusted_years.csv", index=False)
    # Gender / enrolment
    rows = []
    for c, p in P.items():
        rows.append((c, c, 1820, 0, 0.01, 0, 0, 0, 0))  # placeholder trap
        for y in years:
            t = (y - 2000) * (0.2 if p["rich"] else rng.uniform(0.3, 1.2))
            nsf, nsm = min(99, p["ner_s"] + t - rng.uniform(0, 8)), min(99, p["ner_s"] + t)
            npf, npm = min(99.5, nsf + rng.uniform(5, 25)), min(99.5, nsm + rng.uniform(5, 20))
            gt = rng.uniform(60, 120) if p["rich"] else rng.uniform(2, 30)
            if rng.random() < 0.25:
                continue  # sparsity
            rows.append((c, c, y, round(npf, 1), round(npm, 1), round(nsf, 1), round(nsm, 1), round(gt * 1.1, 1), round(gt, 1)))
    for n, code in AGG:
        rows.append((n, code, 2015, 80, 82, 60, 62, 20, 18))
    pd.DataFrame(rows, columns=["Entity", "Code", "Year",
                                "Net enrolment rate, primary, female (%)", "Net enrolment rate, primary, male (%)",
                                "Net enrolment rate, secondary, female (%)", "Net enrolment rate, secondary, male (%)",
                                "Gross enrolment ratio, tertiary, female (%)", "Gross enrolment ratio, tertiary, male (%)"]
                 ).to_csv(out / "gender_edu_gap.csv", index=False)
    # OOS counts
    rows = []
    for c, p in P.items():
        scale = 1e6 * rng.uniform(0.5, 20)
        for y in years:
            k = max(0.0, (100 - p["ner_s"] - (y - 2000) * 0.5) / 100)
            rows.append((c, c, y, int(scale * k * .3 * 1.1), int(scale * k * .3), int(scale * k * 1.2), int(scale * k)))
    for n, code in AGG:
        rows.append((n, code, 2015, 1e7, 1e7, 2e7, 2e7))
    pd.DataFrame(rows, columns=["Entity", "Code", "Year",
                                "Out-of-school children of primary school age, female", "Out-of-school children of primary school age, male",
                                "Out-of-school adolescents and youth of secondary school age, female", "Out-of-school adolescents and youth of secondary school age, male"]
                 ).to_csv(out / "out_of_school_children.csv", index=False)
    # basic edu share
    rows = [(c, c, y, round(rng.uniform(1, 50), 1), round(rng.uniform(10, 60), 1)) for c in P for y in (2015, 2020)]
    pd.DataFrame(rows, columns=["Entity", "Code", "Year", "Share of population with no formal education",
                                "Share of population with some formal education"]).to_csv(out / "basic_edu_share.csv", index=False)
    # World Bank long files (+ an aggregate code that must be filtered out)
    wb = {
        "HD.HCI.EYRS": lambda p, y: p["eyrs"], "HD.HCI.OVRL": lambda p, y: p["q"] * 0.7,
        "SE.XPD.PRIM.PC.ZS": lambda p, y: rng.uniform(8, 20), "SE.XPD.SECO.PC.ZS": lambda p, y: rng.uniform(10, 28),
        "NY.GDP.PCAP.CD": lambda p, y: p["gdp"] * (1.02 ** (y - 2010)),
        "SP.PRM.TOTL.IN": lambda p, y: 1e6 * rng.uniform(0.5, 25), "SP.SEC.TOTL.IN": lambda p, y: 1e6 * rng.uniform(0.5, 25),
    }
    for code, f in wb.items():
        yrs = [2010, 2017, 2018, 2020] if code.startswith("HD.") else range(2010, 2023)
        r = [(c, y, f(p, y)) for c, p in P.items() for y in yrs if rng.random() > 0.15] + [("SSF", 2020, 1.0)]
        pd.DataFrame(r, columns=["iso3", "year", "value"]).to_csv(out / f"wb_{code}.csv", index=False)
    (out / "SYNTHETIC_DO_NOT_USE.txt").write_text("Synthetic fixture for pipeline tests only.\n")
    print(f"fixture written to {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
