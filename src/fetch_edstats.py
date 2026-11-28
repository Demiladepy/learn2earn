"""Convert the vendored World Bank EdStats extract (and HCI 2020) into data/raw/wb_<CODE>.csv long files.

Use when the World Bank API is unreachable. Provenance (publisher, commit URL, licence)
goes to data/raw/wb_access_log.json and from there into the datasheet.

    python -m src.fetch_edstats
"""
from __future__ import annotations

import datetime as dt
import gzip
import io
import json

import pandas as pd

from . import config


def main() -> None:
    raw = gzip.open(config.EDSTATS_FILE, "rt", encoding="utf-8-sig").read()
    d = pd.read_csv(io.StringIO("\n".join(l for l in raw.splitlines() if not l.startswith("#"))))
    years = [c for c in d.columns if c.startswith("Y")]
    log_path = config.RAW / "wb_access_log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else {}
    for code in config.WB_SERIES:
        s = d[d["Code"] == code]
        if s.empty:
            print(f"not in EdStats extract: {code}")
            continue
        long = s.melt(id_vars=["CountryCode"], value_vars=years, var_name="year", value_name="value")
        long["year"] = long["year"].str[1:].astype(int)
        long = long.rename(columns={"CountryCode": "iso3"}).dropna(subset=["value"])
        long[["iso3", "year", "value"]].to_csv(config.RAW / f"wb_{code}.csv", index=False)
        log[code] = {"name": s["Series"].iloc[0], "accessed": dt.date.today().isoformat(),
                     "rows_non_null": int(len(long)), **config.EDSTATS_PROVENANCE}
        print(f"ok {code}: {s['Series'].iloc[0]} ({len(long)} values, years {sorted(long['year'].unique().tolist())})")
    # HCI 2020 (World Bank LearningPoverty repo): append the 2020 vintage to the HCI series
    if config.HCI2020_FILE.exists():
        h = pd.read_csv(config.HCI2020_FILE)
        cols = {"HD.HCI.EYRS": "hd_hci_eyrs", "HD.HCI.EYRS.FE": "hd_hci_eyrs_fe", "HD.HCI.EYRS.MA": "hd_hci_eyrs_ma",
                "HD.HCI.HLOS": "hd_hci_hlos", "HD.HCI.HLOS.FE": "hd_hci_hlos_fe", "HD.HCI.HLOS.MA": "hd_hci_hlos_ma",
                "HD.HCI.OVRL": "hd_hci_ovrl"}
        for code, col in cols.items():
            new = h[["countrycode", "year", col]].dropna().rename(columns={"countrycode": "iso3", col: "value"})
            out = config.RAW / f"wb_{code}.csv"
            old = pd.read_csv(out) if out.exists() else pd.DataFrame(columns=["iso3", "year", "value"])
            both = pd.concat([old[~old["year"].isin(new["year"].unique())], new]).sort_values(["iso3", "year"])
            both.to_csv(out, index=False)
            log.setdefault(code, {})
            log[code]["hci2020"] = {"rows": int(len(new)), **config.LP_PROVENANCE}
            print(f"ok {code}: +{len(new)} values for 2020 from HCI 2020")
    log_path.write_text(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
