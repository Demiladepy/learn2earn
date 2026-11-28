"""M3 Retention and gender.

  transition_gap_{f,m} = primary NER - secondary NER (percentage points)
  gpi_secondary        = female secondary NER / male secondary NER
  oos_rate_{level}     = out-of-school count / school-age population
  oos trend            = slope of out-of-school counts, last 10 years (per year)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, plots
from .metrics import record
from .snapshot import latest, load_panel

SRC = "Case files (UIS via OWID): net enrolment by sex, out-of-school counts; WDI population"


def _slope(g: pd.DataFrame, col: str) -> float:
    g = g.dropna(subset=[col])
    g = g[g["year"] >= g["year"].max() - 10] if len(g) else g
    return float(np.polyfit(g["year"], g[col], 1)[0]) if len(g) >= 3 else np.nan


def build() -> pd.DataFrame:
    p = load_panel()
    oos_cols = [c for c in p.columns if c.startswith("oos_")]
    for lvl in ("primary", "secondary"):
        parts = [c for c in oos_cols if f"_{lvl}_" in c]
        if parts:
            p[f"oos_{lvl}"] = p[parts].sum(axis=1, min_count=1)
    parts = [c for c in ("oos_primary", "oos_secondary") if c in p]
    all_cols = [c for c in oos_cols if c.startswith("oos_all_")]
    if parts:
        p["oos_total"] = p[parts].sum(axis=1, min_count=1)
    else:  # the case file only has the combined primary+secondary count, by sex
        p["oos_total"] = p[all_cols].sum(axis=1, min_count=1)
    for sx in ("f", "m"):
        if f"oos_all_{sx}" in p:
            p[f"oos_{sx}"] = p[f"oos_all_{sx}"]
    cols = ["ner_primary_f", "ner_primary_m", "ner_secondary_f", "ner_secondary_m",
            "oos_primary", "oos_secondary", "oos_total", "oos_f", "oos_m", "pop_prim", "pop_seco"]
    s = latest(p, cols)
    for sx in ("f", "m"):
        s[f"transition_gap_{sx}"] = s[f"ner_primary_{sx}"] - s[f"ner_secondary_{sx}"]
    s["transition_gap"] = s[["transition_gap_f", "transition_gap_m"]].mean(axis=1)
    s["ner_secondary"] = s[["ner_secondary_f", "ner_secondary_m"]].mean(axis=1)
    s["gpi_secondary"] = s["ner_secondary_f"] / s["ner_secondary_m"]
    school_pop = s.get("pop_prim") + s.get("pop_seco") if {"pop_prim", "pop_seco"} <= set(s.columns) else np.nan
    s["oos_rate"] = s["oos_total"] / school_pop
    if {"oos_f", "oos_m"} <= set(s.columns):
        s["oos_female_share"] = s["oos_f"] / (s["oos_f"] + s["oos_m"])
    s["oos_trend_per_year"] = p.groupby("iso3").apply(_slope, "oos_total", include_groups=False).reindex(s.index)
    out = s.reset_index().rename(columns={"index": "iso3"})
    out.to_parquet(config.PROCESSED / "retention.parquet", index=False)

    record("median_transition_gap_f_pp", float(out["transition_gap_f"].median()), "pp", SRC,
           "Median primary minus secondary net enrolment, girls (percentage points)")
    record("median_transition_gap_m_pp", float(out["transition_gap_m"].median()), "pp", SRC,
           "Median primary minus secondary net enrolment, boys (percentage points)")
    record("countries_gpi_below_097", int((out["gpi_secondary"] < 0.97).sum()), "count", SRC,
           "Countries where girls' secondary net enrolment is below 97% of boys' (UNESCO parity band 0.97-1.03)")
    record("oos_total_latest", float(out["oos_total"].sum()), "count", SRC,
           "Sum of latest out-of-school counts, primary and secondary age, countries only")
    figures(out)
    return out


def figures(d: pd.DataFrame) -> None:
    e = d.dropna(subset=["transition_gap_f", "transition_gap_m"]).nlargest(15, "transition_gap").iloc[::-1]
    f, ax = plots.fig(figsize=(6.4, 4.2))
    y = np.arange(len(e))
    ax.barh(y - .2, e["transition_gap_f"], height=.4, color=plots.WARN, label="Girls")
    ax.barh(y + .2, e["transition_gap_m"], height=.4, color=plots.ACCENT, label="Boys")
    ax.set_yticks(y, e["entity"])
    ax.set_xlabel("Primary minus secondary net enrolment, percentage points")
    ax.legend(loc="lower right")
    ax.grid(axis="y", visible=False)
    plots.save(f, "m3_retention_cliff", SRC, "The retention cliff: who drops out between primary and secondary")


if __name__ == "__main__":
    print(build().nlargest(10, "transition_gap")[["entity", "transition_gap_f", "transition_gap_m", "gpi_secondary"]])
