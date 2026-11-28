"""Loading and standardising the OWID-style case files and World Bank series.

OWID files have columns Entity, Code, Year plus one or more value columns with
long descriptive names. Rather than hard-code names we have not seen, each value
column is tagged by keywords (level, sex, measure). The tag map is written to the
datasheet so a human can check it; COLUMN_OVERRIDES fixes any wrong tag.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from . import config

# Fill this if the auto-tagger guesses wrong: {"exact column name": "short_name"}
COLUMN_OVERRIDES: dict[str, str] = {}

ID_COLS = {"entity": "entity", "code": "iso3", "year": "year"}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def read_owid(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    rename = {}
    for c in df.columns:
        key = _norm(c)
        if key in ID_COLS:
            rename[c] = ID_COLS[key]
    df = df.rename(columns=rename)
    missing = {"entity", "iso3", "year"} - set(df.columns)
    if missing:
        raise ValueError(f"{path.name}: missing id columns {missing}; got {list(df.columns)}")
    return df


def split_aggregates(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Countries have a 3-letter ISO code. OWID regions have no code or OWID_ codes."""
    code = df["iso3"].astype("string")
    # ISO3 countries, plus OWID's codes for places with no ISO code (Kosovo = OWID_KOS)
    is_country = (code.str.fullmatch(r"[A-Z]{3}") | code.isin(["OWID_KOS"])).fillna(False)
    return df[is_country].copy(), df[~is_country].copy()


def _sex(name: str) -> str | None:
    n = _norm(name)
    if re.search(r"\bfemale|\bgirls?\b|\bwomen\b", n):
        return "f"
    if re.search(r"\bmale\b|\bboys?\b|\bmen\b", n):
        return "m"
    return None


def _level(name: str) -> str | None:
    n = _norm(name)
    if "primary" in n and "secondary" in n:
        return "all"  # combined count, e.g. OOS "primary and secondary school age"
    for lvl, pat in [("tertiary", r"tertiary"), ("lowersec", r"lower secondary"),
                     ("uppersec", r"upper secondary"), ("secondary", r"secondary"),
                     ("primary", r"primary")]:
        if re.search(pat, n):
            return lvl
    return None


def tag_column(name: str, kind: str) -> str:
    """Return a short, stable name for a value column of a given case file."""
    if name in COLUMN_OVERRIDES:
        return COLUMN_OVERRIDES[name]
    n = _norm(name)
    sex, lvl = _sex(name), _level(name)
    if kind == "lays":
        if "learning" in n and "adjusted" in n:
            return "lays"
        if "expected" in n:
            return "eyrs_case"
    if kind == "oos":
        return f"oos_{lvl or 'all'}_{sex or 't'}"
    if kind == "gender":
        measure = "ger" if "gross" in n else "ner" if ("net" in n or "enrol" in n) else "val"
        return f"{measure}_{lvl or 'all'}_{sex or 't'}"
    if kind == "basic":
        if "no formal" in n or "no education" in n or "without" in n:
            return "share_no_edu"
        if "some" in n or "basic" in n or "at least" in n:
            return "share_some_edu"
    return re.sub(r"[^a-z0-9]+", "_", n).strip("_")[:40]


def load_case(kind: str, raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return (countries_long, aggregates, column_map) for one case file."""
    df = read_owid(raw_dir / config.CASE_FILES[kind])
    value_cols = [c for c in df.columns if c not in ("entity", "iso3", "year")]
    cmap = {c: tag_column(c, kind) for c in value_cols}
    dupes = pd.Series(cmap).duplicated(keep=False)
    if dupes.any():
        # keep names unique; the datasheet shows the clash for a human to fix
        for c in pd.Series(cmap)[dupes].index:
            cmap[c] = cmap[c] + "_" + re.sub(r"[^a-z0-9]+", "", _norm(c))[-6:]
    df = df.rename(columns=cmap)
    for c in cmap.values():
        df[c] = pd.to_numeric(df[c], errors="coerce")
    countries, aggs = split_aggregates(df)
    return countries, aggs, cmap


def load_wb(raw_dir: Path) -> tuple[pd.DataFrame, dict]:
    """Load World Bank series saved by fetch_wb.py (long) or the WB bulk CSV (wide).

    Accepts data/raw/wb_<CODE>.csv in either format:
      long:  iso3,year,value
      wide:  the 'API_<CODE>_DS2_en_csv' download: Country Code + one column per year
    """
    frames, meta, loaded = [], {}, {}
    for code, short in config.WB_SERIES.items():
        hits = sorted(raw_dir.glob(f"wb_{code}.csv")) + sorted(raw_dir.glob(f"API_{code}_DS2*.csv"))
        if not hits:
            meta[code] = {"status": "missing"}
            continue
        if short in loaded:  # an alternative code for a variable we already have
            meta[code] = {"status": f"skipped: {short} already loaded from {loaded[short]}"}
            continue
        loaded[short] = code
        p = hits[0]
        if p.name.startswith("API_"):
            w = pd.read_csv(p, skiprows=4)
            years = [c for c in w.columns if re.fullmatch(r"\d{4}", str(c))]
            long = w.melt(id_vars=["Country Code"], value_vars=years, var_name="year", value_name="value")
            long = long.rename(columns={"Country Code": "iso3"})
        else:
            long = pd.read_csv(p)
        long["year"] = long["year"].astype(int)
        long["value"] = pd.to_numeric(long["value"], errors="coerce")
        long = long.dropna(subset=["value"])
        long["var"] = short
        frames.append(long[["iso3", "year", "var", "value"]])
        meta[code] = {"status": "ok", "file": p.name, "rows": int(len(long)),
                      "countries": int(long["iso3"].nunique()),
                      "years": f"{long['year'].min()}-{long['year'].max()}" if len(long) else ""}
    if not frames:
        return pd.DataFrame(columns=["iso3", "year"]), meta
    wb = pd.concat(frames).pivot_table(index=["iso3", "year"], columns="var", values="value").reset_index()
    wb.columns.name = None
    return wb, meta
