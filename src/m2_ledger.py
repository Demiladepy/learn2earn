"""M2 Learning waste ledger.

Per country (latest data):
  lost_years   = EYRS - LAYS            (school years that produce no learning)
  waste_share  = 1 - LAYS / EYRS
  spend per student (USD) = spend % of GDP per capita / 100 * GDP per capita, by level
  annual spend (USD)      = sum over levels of spend per student * enrolled students
                            (enrolled = school-age population * net enrolment, else population)
  waste_usd_annual        = waste_share * annual spend          <- HEADLINE
  waste_usd_cohort        = waste_share * mean spend per student * EYRS * school-age population
                            (plan p.4 formula; cumulative over a full schooling, ~EYRS x annual)

EYRS comes from the World Bank HCI series; if missing, the case file's own column is used.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, plots
from .metrics import record
from .snapshot import latest, load_panel

SRC = "World Bank HCI (LAYS, EYRS), WDI (spend, GDP, population); team calculation"


def build() -> pd.DataFrame:
    panel = load_panel()
    for lvl in ("primary", "secondary"):
        f, m = f"ner_{lvl}_f", f"ner_{lvl}_m"
        if f in panel and m in panel:
            panel[f"ner_{lvl}"] = panel[[f, m]].mean(axis=1)
    cols = ["lays", "eyrs", "eyrs_case", "xpd_prim", "xpd_seco", "gdp_pc", "pop_prim", "pop_seco",
            "ner_primary", "ner_secondary"]
    s = latest(panel, cols)
    if "eyrs" not in s and "eyrs_case" in s:
        s["eyrs"], s["eyrs_year"] = s["eyrs_case"], s["eyrs_case_year"]
    elif "eyrs_case" in s:
        s["eyrs"] = s["eyrs"].fillna(s["eyrs_case"])

    # Year alignment: LAYS must come from the same HCI year as EYRS (EYRS exists only for 2017
    # in the EdStats extract). Mixing LAYS 2020 with EYRS 2017 would invent waste.
    lays_at = panel.dropna(subset=["lays"]).set_index(["iso3", "year"])["lays"]
    for iso in s.index[s["eyrs"].notna()]:
        y = int(s.at[iso, "eyrs_year"])
        if (iso, y) in lays_at.index:
            s.at[iso, "lays"], s.at[iso, "lays_year"] = lays_at[(iso, y)], y
        else:
            s.at[iso, "lays"] = np.nan  # no same-year LAYS: leave out rather than mix vintages

    # Consistency check against the HCI definition LAYS = EYRS x HLO / 625.
    extra = latest(panel, ["hlo", "eyrs_f", "eyrs_m", "hlo_f", "hlo_m"])
    s = s.join(extra.drop(columns="entity"))
    if "hlo" in s:
        implied = s["eyrs"] * s["hlo"] / 625
        both = s[["lays"]].assign(implied=implied).dropna()
        if len(both):
            mx = float((both["lays"] - both["implied"]).abs().max())
            record("lays_check_max_abs_diff", "below 0.01" if mx < 0.01 else f"{mx:.2f}", "text", SRC,
                   "Max |LAYS (case file) - EYRS x HLO/625 (World Bank)| over countries; verifies the two sources agree")
            record("lays_check_countries", int(len(both)), "count", SRC, "Countries in the LAYS consistency check")
    # Gendered learning gap (HCI components by sex)
    if {"eyrs_f", "hlo_f", "eyrs_m", "hlo_m"} <= set(s.columns):
        s["waste_share_f"] = 1 - s["hlo_f"] / 625
        s["waste_share_m"] = 1 - s["hlo_m"] / 625
        s["lays_f"], s["lays_m"] = s["eyrs_f"] * s["hlo_f"] / 625, s["eyrs_m"] * s["hlo_m"] / 625

    s["lost_years"] = (s["eyrs"] - s["lays"]).clip(lower=0)
    s["waste_share"] = (1 - s["lays"] / s["eyrs"]).clip(0, 1)
    s["spend_prim_usd"] = s["xpd_prim"] / 100 * s["gdp_pc"]
    s["spend_seco_usd"] = s["xpd_seco"] / 100 * s["gdp_pc"]
    enr_p = s["pop_prim"] * (s["ner_primary"].fillna(100) / 100)
    enr_s = s["pop_seco"] * (s["ner_secondary"].fillna(100) / 100)
    s["annual_spend_usd"] = s["spend_prim_usd"] * enr_p + s["spend_seco_usd"] * enr_s
    s["waste_usd_annual"] = s["waste_share"] * s["annual_spend_usd"]
    school_pop = s["pop_prim"] + s["pop_seco"]
    mean_spend = (s["spend_prim_usd"] * s["pop_prim"] + s["spend_seco_usd"] * s["pop_seco"]) / school_pop
    s["waste_usd_cohort"] = s["waste_share"] * mean_spend * s["eyrs"] * school_pop
    s["school_age_pop"] = school_pop
    s["waste_usd_share"] = s["waste_usd_annual"] / s["waste_usd_annual"].sum()
    # Oldest input year among those used: feeds M6 uncertainty.
    yr_cols = [f"{c}_year" for c in ["lays", "eyrs", "xpd_prim", "xpd_seco", "gdp_pc"] if f"{c}_year" in s]
    s["oldest_input_year"] = s[yr_cols].min(axis=1)
    s["ledger_complete"] = s[["waste_share", "waste_usd_annual"]].notna().all(axis=1)

    out = s.reset_index().rename(columns={"index": "iso3"})
    out.to_parquet(config.PROCESSED / "ledger.parquet", index=False)

    ok = out[out["ledger_complete"]]
    record("ledger_countries", int(len(ok)), "count", SRC, "Countries with LAYS, EYRS, spend, GDP and population")
    record("ledger_total_usd_annual", float(ok["waste_usd_annual"].sum()), "USD", SRC,
           "Sum over countries of waste share x annual public spend on enrolled primary and secondary students")
    record("ledger_total_usd_cohort", float(ok["waste_usd_cohort"].sum()), "USD", SRC,
           "Plan formula: waste share x spend per student x EYRS x school-age population")
    w = out.dropna(subset=["waste_share", "school_age_pop"])
    record("median_waste_share_pct", float(100 * out["waste_share"].median()), "%", SRC, "Median of 1 - LAYS/EYRS")
    record("median_lost_years", float(out["lost_years"].median()), "years", SRC, "Median of EYRS - LAYS")
    record("pop_weighted_waste_share_pct", float(100 * np.average(w["waste_share"], weights=w["school_age_pop"])),
           "%", SRC, "School-age-population-weighted 1 - LAYS/EYRS")
    top = ok.nlargest(1, "waste_usd_annual").iloc[0]
    record("ledger_top_country", str(top["entity"]), "text", SRC, "Largest annual learning waste in USD")
    record("ledger_top_country_usd", float(top["waste_usd_annual"]), "USD", SRC, "Annual learning waste, top country")
    record("ledger_top10_share_pct", float(100 * ok.nlargest(10, "waste_usd_annual")["waste_usd_annual"].sum()
                                           / ok["waste_usd_annual"].sum()), "%", SRC, "Share of total waste in top 10 countries")
    figures(out)
    return out


def figures(d: pd.DataFrame) -> None:
    ok = d[d["ledger_complete"]].nlargest(15, "waste_usd_annual").iloc[::-1]
    f, ax = plots.fig(figsize=(6.4, 4.2))
    ax.barh(ok["entity"], ok["waste_usd_annual"] / 1e9, color=plots.ACCENT)
    ax.set_xlabel("Public spending producing no learning, USD billion per year")
    ax.grid(axis="y", visible=False)
    plots.save(f, "m2_ledger_top15", SRC, "Where education spending stops producing learning")

    e = d.dropna(subset=["eyrs", "lays"])
    f, ax = plots.fig()
    ax.scatter(e["eyrs"], e["lays"], s=14, color=plots.ACCENT, alpha=.75)
    lim = [0, max(14.5, float(e["eyrs"].max()) + .5)]
    ax.plot(lim, lim, color="#999999", lw=1, ls="--")
    ax.text(lim[1] * .62, lim[1] * .66, "all schooling = learning", color="#777777", fontsize=8, rotation=33)
    ax.set_xlabel("Expected years of school")
    ax.set_ylabel("Learning-adjusted years")
    ax.set_xlim(lim); ax.set_ylim(lim)
    plots.save(f, "m2_access_vs_learning", SRC, "Access is not learning: the gap below the line is waste")


if __name__ == "__main__":
    print(build().sort_values("waste_usd_annual", ascending=False).head(10)[["entity", "waste_share", "waste_usd_annual"]])
