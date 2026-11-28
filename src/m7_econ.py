"""M7 Economic cost, inside the Human Capital Index framework.

One cited conversion (config.RETURN_PER_YEAR, the HCI's return to a year of school):
  productivity_shortfall = 1 - exp(-r * lost_years)       per child, as a future worker
  future_gdp_at_stake    = shortfall * GDP per capita * school-age population
                           (annual output forgone once today's school-age children work,
                            using GDP per capita as a proxy for output per worker)
This stays within the HCI's own logic; it does not invent a new return.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, plots
from .metrics import record

SRC = f"World Bank HCI methodology (return {config.RETURN_PER_YEAR:.0%} per school year), WDI GDP per capita; team calculation"


def build() -> pd.DataFrame:
    d = pd.read_parquet(config.PROCESSED / "ledger.parquet")
    d["productivity_shortfall"] = 1 - np.exp(-config.RETURN_PER_YEAR * d["lost_years"])
    d["future_gdp_at_stake_usd"] = d["productivity_shortfall"] * d["gdp_pc"] * d["school_age_pop"]
    out = d[["iso3", "entity", "lost_years", "productivity_shortfall", "future_gdp_at_stake_usd", "gdp_pc", "school_age_pop"]]
    out.to_parquet(config.PROCESSED / "econ.parquet", index=False)

    ok = out.dropna(subset=["future_gdp_at_stake_usd"])
    record("econ_median_shortfall_pct", float(100 * ok["productivity_shortfall"].median()), "%", SRC,
           "Median future productivity shortfall per child from unlearned school years")
    record("econ_total_future_gdp_at_stake_usd", float(ok["future_gdp_at_stake_usd"].sum()), "USD", SRC,
           "Annual output forgone once today's school-age children work, summed over countries")
    alt = 1 - np.exp(-config.RETURN_PER_YEAR_SENSITIVITY * ok["lost_years"])
    record("econ_total_future_gdp_at_stake_usd_hi", float((alt * ok["gdp_pc"] * ok["school_age_pop"]).sum()), "USD",
           SRC.replace(f"{config.RETURN_PER_YEAR:.0%}", f"{config.RETURN_PER_YEAR_SENSITIVITY:.1%}"),
           "Sensitivity: same calculation with the literature-average return of 10.1% per school year")
    f, ax = plots.fig(figsize=(6.4, 4.2))
    top = ok.nlargest(15, "future_gdp_at_stake_usd").iloc[::-1]
    ax.barh(top["entity"], top["future_gdp_at_stake_usd"] / 1e9, color=plots.ACCENT)
    ax.set_xlabel("Future annual output at stake, USD billion")
    ax.grid(axis="y", visible=False)
    plots.save(f, "m7_econ_cost", SRC, "Unlearned years become lost future output")
    return out


if __name__ == "__main__":
    print(build().nlargest(10, "future_gdp_at_stake_usd"))
