"""Download the World Bank series in config.WB_SERIES to data/raw/wb_<CODE>.csv.

Run from the repo root on a normal internet connection:
    python -m src.fetch_wb

Writes long files (iso3, year, value) and data/raw/wb_access_log.json with the
access date, which the datasheet cites. If the API is unreachable, download the
CSV for each code from https://data.worldbank.org/indicator/<CODE> and drop the
API_<CODE>_DS2_en_csv_*.csv file into data/raw/; io_utils.load_wb reads both.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.request

import pandas as pd

from . import config

API = "https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=1990:2025"


def fetch(code: str) -> pd.DataFrame:
    with urllib.request.urlopen(API.format(code=code), timeout=60) as r:
        payload = json.load(r)
    if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
        raise RuntimeError(f"{code}: unexpected response {str(payload)[:200]}")
    rows = [{"iso3": d["countryiso3code"], "year": int(d["date"]), "value": d["value"],
             "indicator_name": d["indicator"]["value"]}
            for d in payload[1] if d.get("countryiso3code")]
    return pd.DataFrame(rows)


def main() -> int:
    config.RAW.mkdir(parents=True, exist_ok=True)
    log = {}
    failed = []
    for code in config.WB_SERIES:
        try:
            df = fetch(code)
        except Exception as e:  # noqa: BLE001 - report and continue
            print(f"FAILED {code}: {e}")
            failed.append(code)
            continue
        out = config.RAW / f"wb_{code}.csv"
        df[["iso3", "year", "value"]].to_csv(out, index=False)
        name = df["indicator_name"].iloc[0] if len(df) else ""
        log[code] = {"name": name, "accessed": dt.date.today().isoformat(),
                     "rows_non_null": int(df["value"].notna().sum()), "url": API.format(code=code)}
        print(f"ok {code}: {name} ({log[code]['rows_non_null']} non-null rows)")
    (config.RAW / "wb_access_log.json").write_text(json.dumps(log, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
