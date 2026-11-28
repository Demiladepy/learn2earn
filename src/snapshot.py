"""Latest-value snapshot per country, with the year each value comes from.

Data age feeds the M6 uncertainty intervals, so it is kept, not discarded.
"""
from __future__ import annotations

import pandas as pd

from . import config


def latest(panel: pd.DataFrame, cols: list[str], min_year: int = 2010) -> pd.DataFrame:
    out = []
    p = panel[panel["year"] >= min_year]
    for c in cols:
        if c not in p.columns:
            continue
        s = p.dropna(subset=[c]).sort_values("year").groupby("iso3").tail(1)[["iso3", "year", c]]
        out.append(s.rename(columns={"year": f"{c}_year"}).set_index("iso3"))
    snap = pd.concat(out, axis=1) if out else pd.DataFrame()
    names = panel.drop_duplicates("iso3").set_index("iso3")["entity"]
    snap.insert(0, "entity", names.reindex(snap.index))
    return snap


def load_panel() -> pd.DataFrame:
    return pd.read_parquet(config.PROCESSED / "panel.parquet")
