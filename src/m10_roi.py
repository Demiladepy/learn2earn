"""M10 Learning return on investment: business-as-usual cost of a learning-adjusted year
versus evidence-backed "smart buys".

  cost per student-year (USD)  = annual public spend on enrolled students / enrolled students   (M2 inputs)
  learning per school year     = LAYS / EYRS                       (share of a school year that becomes learning)
  BAU cost per LAYS (USD)      = cost per student-year / (LAYS / EYRS)

Benchmark: interventions that target instruction to learning level, or structured lesson plans
with linked materials, "can yield on average around 3 additional LAYS per $100"
(Angrist, Evans, Filmer, Glennerster, Rogers and Sabarwal 2024, CGD Working Paper 558, p. 2),
i.e. about $33 per LAYS. Typology fixes are mapped to the Global Education Evidence Advisory
Panel's "Smart Buys" tiers (GEEAP 2020).

Caveats, stated wherever the ratio is shown:
- BAU cost is an AVERAGE cost of the whole system; the benchmark is the MARGINAL cost of an added
  programme. The ratio says where the marginal dollar is likely to buy more learning, not that a
  system could be replaced by a programme.
- LAYS gains from interventions are context-specific and not additive (Angrist et al. 2024, fn. 3).
- The evidence base is mostly low- and middle-income countries, so headline medians use only
  World Bank low-income and lower-middle-income countries.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, plots
from .metrics import record

BEST_BUY_LAYS_PER_100 = 3.0          # Angrist et al. (2024), CGD WP 558, p. 2 ("around 3 additional LAYS per $100")
BEST_BUY_COST_PER_LAYS = 100 / BEST_BUY_LAYS_PER_100
CONSERVATIVE_LAYS_PER_100 = 1.0      # team sensitivity: a third of the benchmark
LMIC = {"Low income", "Lower middle income"}
SRC = ("World Bank HCI and EdStats (team calculation); Angrist et al. 2024, CGD WP 558; "
       "GEEAP 2020 Smart Buys")

# Typology -> evidence-backed actions (GEEAP 2020 tiers; Angrist et al. 2024 categories)
EVIDENCE = {
    "Retention first": [
        ("Great Buy", "Give parents and children information on the returns to, costs and quality of education"),
        ("Good Buy", "Reduce travel time to school (community or village-based schools where distance binds)"),
        ("Good Buy", "Merit- or need-based scholarships for disadvantaged children, designed to target dropout risk"),
        ("Bad Buy", "Cash transfers used as a learning tool: raise enrolment without raising learning, at high cost"),
    ],
    "Quality first": [
        ("Good Buy", "Structured lesson plans with linked student materials, teacher coaching and monitoring"),
        ("Good Buy", "Target teaching to learning level, not grade (Teaching at the Right Level)"),
        ("Good Buy", "Adaptive software that targets learning level, only where power and devices exist"),
        ("Bad Buy", "Additional inputs alone (textbooks, laptops, grants) without changes in teaching"),
    ],
    "Double gap": [
        ("Great Buy", "Information on returns to education: cheapest lever for both enrolment and effort"),
        ("Good Buy", "Targeted instruction plus structured pedagogy, so new enrollees actually learn"),
        ("Good Buy", "Reduce travel time where distance is the access constraint"),
        ("Bad Buy", "Building access first and fixing quality later: enrolment gains then produce little learning"),
    ],
    "Sustain": [
        ("Good Buy", "Quality pre-primary education, so children arrive ready to learn"),
        ("Promising", "Teacher accountability and community feedback where effort is the bottleneck"),
        ("Bad Buy", "Hardware and input spending without a teaching model"),
    ],
}
# The brief's "reusable materials" question, answered by the evidence:
MATERIALS_NOTE = ("Reusable textbooks and materials pay off when they are linked to structured lesson plans and "
                  "teacher support (a Good Buy); provided alone they are an input-only Bad Buy (GEEAP 2020).")


def build() -> pd.DataFrame:
    led = pd.read_parquet(config.PROCESSED / "ledger.parquet")
    typ = pd.read_parquet(config.PROCESSED / "typology.parquet")[["iso3", "type"]]
    meta = pd.read_csv(config.COUNTRY_META_FILE)[["countrycode", "incomelevelname", "regionname"]] \
        if config.COUNTRY_META_FILE.exists() else pd.DataFrame(columns=["countrycode", "incomelevelname", "regionname"])

    enr = (led["pop_prim"] * led["ner_primary"].fillna(100) / 100) + (led["pop_seco"] * led["ner_secondary"].fillna(100) / 100)
    d = led[["iso3", "entity", "lays", "eyrs", "annual_spend_usd", "school_age_pop"]].copy()
    d["cost_per_student_year"] = led["annual_spend_usd"] / enr
    d["learning_per_school_year"] = led["lays"] / led["eyrs"]
    d["bau_cost_per_lays"] = d["cost_per_student_year"] / d["learning_per_school_year"]
    d["bau_lays_per_100"] = 100 / d["bau_cost_per_lays"]
    d["best_buy_multiple"] = d["bau_cost_per_lays"] / BEST_BUY_COST_PER_LAYS
    d["conservative_multiple"] = d["bau_cost_per_lays"] / (100 / CONSERVATIVE_LAYS_PER_100)
    d = d.merge(typ, on="iso3", how="left").merge(meta, left_on="iso3", right_on="countrycode", how="left").drop(columns="countrycode")
    d.to_parquet(config.PROCESSED / "roi.parquet", index=False)

    ok = d.dropna(subset=["bau_cost_per_lays"])
    lm = ok[ok["incomelevelname"].isin(LMIC)]
    record("roi_best_buy_cost_per_lays_usd", BEST_BUY_COST_PER_LAYS, "USD", SRC,
           "Cost of one LAYS at the evidence benchmark of about 3 LAYS per $100 (Angrist et al. 2024)")
    record("roi_countries_lmic", int(len(lm)), "count", SRC, "Low- and lower-middle-income countries with a BAU cost per LAYS")
    record("roi_median_bau_cost_per_lays_lmic_usd", float(lm["bau_cost_per_lays"].median()), "USD", SRC,
           "Median business-as-usual public cost of one learning-adjusted year, low and lower-middle income")
    record("roi_median_multiple_lmic", float(lm["best_buy_multiple"].median()), "x", SRC,
           "Median ratio of BAU cost per LAYS to the best-buy benchmark, low and lower-middle income")
    record("roi_share_above_conservative_lmic_pct", float(100 * (lm["conservative_multiple"] > 1).mean()), "%", SRC,
           "Share of these countries where BAU costs more per LAYS than even 1 LAYS per $100 (a third of the benchmark)")
    figure(lm)
    write_evidence_doc()
    return d


def figure(lm: pd.DataFrame, n_show: int = 25) -> None:
    from matplotlib.ticker import FixedLocator, FixedFormatter
    e = lm.dropna(subset=["bau_cost_per_lays"]).nlargest(n_show, "school_age_pop").sort_values("bau_cost_per_lays").iloc[::-1]
    f, ax = plots.fig(figsize=(6.4, 5.0))
    y = np.arange(len(e))
    ax.hlines(y, BEST_BUY_COST_PER_LAYS, e["bau_cost_per_lays"], color=plots.MUTED, lw=2)
    ax.scatter(e["bau_cost_per_lays"], y, s=22, color=plots.ACCENT, zorder=3, label="Today: public cost per learning-adjusted year")
    ax.axvline(BEST_BUY_COST_PER_LAYS, color=plots.WARN, lw=1.6, label=r"Best buys: about 3 LAYS per \$100 (\$33)")
    ax.axvline(100 / CONSERVATIVE_LAYS_PER_100, color=plots.WARN, lw=1, ls="--", label=r"Conservative: 1 LAYS per \$100")
    ax.set_xscale("log")
    ticks = [30, 100, 300, 1000]
    ax.xaxis.set_major_locator(FixedLocator(ticks)); ax.xaxis.set_major_formatter(FixedFormatter([f"${t:,}" for t in ticks]))
    ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.set_xlim(20, max(1500, e["bau_cost_per_lays"].max() * 1.3))
    ax.set_yticks(y, e["entity"], fontsize=8)
    ax.set_xlabel("USD per learning-adjusted year of school (log scale), 25 largest low/lower-middle-income systems")
    ax.legend(loc="upper right", fontsize=7)
    ax.grid(axis="y", visible=False)
    plots.save(f, "m10_cost_per_lays", "World Bank HCI and EdStats; Angrist et al. 2024 (CGD WP 558); GEEAP 2020. "
               "Average system cost vs marginal programme cost",
               "Today's spending buys a learning-adjusted year at many times the best-buy cost")


def write_evidence_doc() -> None:
    L = ["# Evidence map: what each country type should buy", "",
         "Generated by `src/m10_roi.py`. Tiers from the Global Education Evidence Advisory Panel (GEEAP 2020), "
         "*Cost-Effective Approaches to Improve Global Learning: What Does Recent Evidence Tell Us Are \"Smart Buys\" "
         "for Improving Learning in Low- and Middle-Income Countries?*; cost-effectiveness from Angrist, Evans, Filmer, "
         "Glennerster, Rogers and Sabarwal (2024), *How to Improve Education Outcomes Most Efficiently? A Review of the "
         "Evidence Using a Unified Metric*, CGD Working Paper 558.", "",
         f"**Reusable materials (the brief's SDG 12 question).** {MATERIALS_NOTE}", ""]
    for t, rows in EVIDENCE.items():
        L += [f"## {t}", "", "| Tier | Action |", "|---|---|"] + [f"| {tier} | {a} |" for tier, a in rows] + [""]
    L += ["## How to read the cost comparison", "",
          "Business-as-usual (BAU) cost per learning-adjusted year is the system's *average* cost; the best-buy "
          "benchmark (about 3 LAYS per $100, i.e. about $33 per LAYS) is the *marginal* cost of adding a proven programme. "
          "The gap shows where the next dollar is likely to buy more learning. It does not mean a school system could be "
          "replaced by a programme, and LAYS gains from different programmes are context-specific and not additive.", ""]
    (config.DOCS / "evidence.md").write_text("\n".join(L))


if __name__ == "__main__":
    d = build()
    print(d.dropna(subset=["bau_cost_per_lays"]).query("incomelevelname in @LMIC")
          .sort_values("bau_cost_per_lays")[["entity", "cost_per_student_year", "learning_per_school_year",
                                             "bau_cost_per_lays", "best_buy_multiple", "type"]].round(2).to_string())
