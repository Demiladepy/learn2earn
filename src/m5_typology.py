"""M5 Typology: access gap x learning gap -> four country types, four fixes.

  access_gap   = 100 - secondary net enrolment (pp)        from M3
  learning_gap = 1 - LAYS / EYRS (waste share)              from M2
Cut points are the medians across countries with both values (stated on the chart).
"""
from __future__ import annotations

import pandas as pd

from . import config, plots
from .metrics import record

SRC = "Case files (UIS via OWID), World Bank HCI; team typology"
TYPES = {
    (False, False): ("Sustain", "Low access and learning gaps: protect spending, invest in quality pre-primary, share what works"),
    (True, False): ("Retention first", "Children learn when in school but too many leave: information on returns to school, "
                                       "shorter travel to school, scholarships targeted at dropout risk"),
    (False, True): ("Quality first", "Children stay but learn little: structured lesson plans with linked reusable materials "
                                     "and teacher coaching, teaching at the right level (not inputs alone)"),
    (True, True): ("Double gap", "Both gaps: cheap information on returns to school plus targeted instruction, so that "
                                 "new enrollees actually learn"),
}
COLORS = {"Sustain": "#888888", "Retention first": "#c2582b", "Quality first": "#1f5fa8", "Double gap": "#7a5195"}


def build() -> pd.DataFrame:
    led = pd.read_parquet(config.PROCESSED / "ledger.parquet")[["iso3", "entity", "waste_share", "school_age_pop"]]
    ret = pd.read_parquet(config.PROCESSED / "retention.parquet")[["iso3", "ner_secondary", "transition_gap"]]
    d = led.merge(ret, on="iso3", how="outer")
    d["access_gap"] = 100 - d["ner_secondary"]
    d["learning_gap"] = d["waste_share"]
    both = d.dropna(subset=["access_gap", "learning_gap"])
    a_cut, l_cut = both["access_gap"].median(), both["learning_gap"].median()
    hi_a, hi_l = d["access_gap"] > a_cut, d["learning_gap"] > l_cut
    d["type"] = [TYPES[(a, l)][0] if ok else None for a, l, ok in
                 zip(hi_a, hi_l, d[["access_gap", "learning_gap"]].notna().all(axis=1))]
    d["intervention"] = d["type"].map({v[0]: v[1] for v in TYPES.values()})
    d.attrs.update(access_cut=a_cut, learning_cut=l_cut)
    d.to_parquet(config.PROCESSED / "typology.parquet", index=False)

    for t, _ in TYPES.values():
        record(f"typology_n_{t.lower().replace(' ', '_')}", int((d["type"] == t).sum()), "count", SRC,
               f"Countries of type '{t}' (median split)")
    record("typology_access_cut_pp", float(a_cut), "pp", SRC, "Median access gap, pp (100 - secondary NER)")
    record("typology_learning_cut_pct", float(100 * l_cut), "%", SRC, "Median learning gap, 1 - LAYS/EYRS")
    figures(d, a_cut, l_cut)
    return d


def figures(d: pd.DataFrame, a_cut: float, l_cut: float) -> None:
    e = d.dropna(subset=["type"])
    f, ax = plots.fig(figsize=(6.4, 4.4))
    for t, g in e.groupby("type"):
        ax.scatter(g["access_gap"], 100 * g["learning_gap"], s=18, color=COLORS[t], label=t, alpha=.85)
    ax.axvline(a_cut, color="#999999", lw=1, ls="--")
    ax.axhline(100 * l_cut, color="#999999", lw=1, ls="--")
    for _, r in e.nlargest(8, "school_age_pop").iterrows():
        ax.annotate(r["entity"], (r["access_gap"], 100 * r["learning_gap"]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("Access gap: 100 - secondary net enrolment (pp)")
    ax.set_ylabel("Learning gap: share of schooling without learning (%)")
    ax.legend(loc="lower right", fontsize=8)
    plots.save(f, "m5_typology", SRC, "Four kinds of countries, four fixes")


if __name__ == "__main__":
    print(build()["type"].value_counts())
