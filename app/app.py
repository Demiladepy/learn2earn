"""M8 LROI decision tool (Streamlit).

    streamlit run app/app.py

Reads only the processed outputs of run_all.py; no analysis happens here except
the scenario re-score, which reuses the M6 scoring and proof code.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import config  # noqa: E402
from src.m6_certify import COMPS, _query, _scale  # noqa: E402
from src.m10_roi import BEST_BUY_COST_PER_LAYS, EVIDENCE, MATERIALS_NOTE  # noqa: E402

st.set_page_config(page_title="LROI: Learning Return on Investment", page_icon=":books:", layout="wide")
P = config.PROCESSED


@st.cache_data
def load():
    d = {n: pd.read_parquet(P / f"{n}.parquet") for n in ["ledger", "retention", "forecast", "typology", "econ", "certified"]
         if (P / f"{n}.parquet").exists()}
    d["roi"] = pd.read_parquet(P / "roi.parquet") if (P / "roi.parquet").exists() else pd.DataFrame(columns=["iso3"])
    m = {x["name"]: x for x in json.loads((config.RESULTS / "metrics.json").read_text())}
    info = P / "run_info.json"
    synthetic = json.loads(info.read_text()).get("synthetic", False) if info.exists() else False
    return d, m, synthetic


try:
    D, M, SYN = load()
except FileNotFoundError:
    st.error("No processed data yet. Run `python run_all.py` first.")
    st.stop()

cert = D["certified"].copy()


def num(v, spec: str, pre: str = "", post: str = "", scale: float = 1.0) -> str:
    """Format a value for display; missing data reads 'n/a', never 'nan'."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "n/a"
    return "n/a" if v != v else f"{pre}{v / scale:{spec}}{post}"
k = config.TOP_K

st.title("Learning Return on Investment")
st.caption("Where education spending stops producing learning, what it costs, and which countries to target first, proven.")
st.caption("Team Oyster: Demilade Ayeku, Noah Folakemi Oyebola, Ayooluwa Osisanwo. 10Alytics Global Hackathon 2026, Education Track. "
           "[Code and data](https://github.com/Demiladepy/learn2earn)")
if SYN:
    st.warning("Running on a synthetic test fixture. These numbers are not findings.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Public spend producing no learning, per year", M.get("ledger_total_usd_annual", {}).get("display", "n/a"))
c2.metric("Median share of schooling without learning", M.get("median_waste_share_pct", {}).get("display", "n/a"))
c3.metric("Countries proven in the top 20", M.get("m6_proven_top20", {}).get("display", "n/a"),
          help="Top 20 for every allowed weighting and every data value in its uncertainty range (Z3 proof)")
c4.metric("Countries off track for 2030", M.get("m4_countries_off_track", {}).get("display", "n/a"))

tab_rank, tab_country, tab_scen, tab_method = st.tabs(["Certified ranking", "Country view", "Scenario", "Method"])

# ------------------------------------------------------------------ ranking
with tab_rank:
    st.subheader("Where to act first: proven rank ranges under uncertainty")
    st.write("**Certified in**: in the top list for every allowed weighting and every value in its uncertainty range. "
             "**Uncertain**: depends on data or weights. **Certified out**: cannot reach the list.")
    st.image(str(config.FIGURES / "m6_rank_bounds.png"), use_container_width=True)
    rank_cols = [c for c in ("best_rank", "worst_rank") if c in cert]
    show = cert[["entity", "status", "score", "point_rank", *rank_cols, "robustness_factor", "settle_at_own_interval_pct"]].rename(columns={
        "entity": "Country", "status": "Status", "score": "Score (mid weights)", "point_rank": "Point rank",
        "best_rank": "Proven best rank", "worst_rank": "Proven worst rank",
        "robustness_factor": "Robustness (x wider intervals)", "settle_at_own_interval_pct": "Settles if own interval shrinks to (%)"})
    status_filter = st.multiselect("Show", ["certified in", "uncertain", "certified out"], default=["certified in", "uncertain"])
    st.dataframe(show[show["Status"].isin(status_filter)].sort_values("Point rank"), hide_index=True, use_container_width=True)

# ------------------------------------------------------------------ country
names = cert.sort_values("point_rank")["entity"].tolist()
with tab_country:
    who = st.selectbox("Country", names, key="country")
    iso = cert.loc[cert["entity"] == who, "iso3"].iloc[0]
    row = lambda n: D[n][D[n]["iso3"] == iso].iloc[0] if (D[n]["iso3"] == iso).any() else pd.Series(dtype=float)  # noqa: E731
    L, R, T, F, E, C = row("ledger"), row("retention"), row("typology"), row("forecast"), row("econ"), row("certified")
    a, b, c = st.columns(3)
    a.metric("Expected years of school", num(L.get('eyrs'), ".1f"))
    a.metric("Learning-adjusted years", num(L.get('lays'), ".1f"))
    a.metric("Share of schooling without learning", num(L.get('waste_share'), ".0f", post="%", scale=0.01))
    b.metric("Public spend producing no learning", num(L.get('waste_usd_annual'), ",.2f", "$", " bn / yr", 1e9))
    b.metric("Future output at stake", num(E.get('future_gdp_at_stake_usd'), ",.1f", "$", " bn / yr", 1e9))
    b.metric("Type", str(T.get("type", "n/a")))
    c.metric("Secondary net enrolment, latest", num(F.get('y0'), ".0f", post="%"))
    c.metric("2030 forecast", num(F.get('ner_sec_2030'), ".0f", post="%") + (f" ({num(F.get('ner_sec_2030_lo'), '.0f')}-{num(F.get('ner_sec_2030_hi'), '.0f')})" if F.get('ner_sec_2030') == F.get('ner_sec_2030') and 'ner_sec_2030' in F else ""))
    if "worst_rank" in C and C.get("worst_rank") == C.get("worst_rank"):
        c.metric("Proven priority rank", f"{int(C['best_rank'])} to {int(C['worst_rank'])}",
                 help=f"Rank at mid weights: {int(C.get('point_rank', 0))}. Bounds hold for every allowed weighting and data value.")
    else:
        c.metric("Priority status", f"{C.get('status', 'n/a')} (point rank {int(C.get('point_rank', 0))})")
    st.info(f"**Recommended fix:** {T.get('intervention', 'n/a')}")
    Rr = row("roi")
    r1, r2 = st.columns(2)
    r1.metric("Public cost per learning-adjusted year today", num(Rr.get("bau_cost_per_lays"), ",.0f", "$"),
              help="Annual public spend per enrolled student divided by the share of a school year that becomes learning (LAYS/EYRS).")
    r2.metric("Best evidence-backed programmes", f"${BEST_BUY_COST_PER_LAYS:,.0f}",
              help="About 3 LAYS per $100 for targeted instruction or structured lesson plans (Angrist et al. 2024, CGD WP 558).")
    if Rr.get("best_buy_multiple") == Rr.get("best_buy_multiple") and "best_buy_multiple" in Rr:
        st.caption(f"Today a learning-adjusted year costs about {Rr['best_buy_multiple']:.1f}x the best-buy benchmark. "
                   "This compares the system's average cost with a programme's marginal cost: it shows where the next "
                   "dollar is likely to buy more learning, not that schools could be replaced.")
    with st.expander("What the evidence says to buy for this type (GEEAP 2020 Smart Buys)", expanded=True):
        for tier, action in EVIDENCE.get(str(T.get("type")), []):
            st.markdown(f"- **{tier}**: {action}")
        st.caption(MATERIALS_NOTE)
    gap = pd.DataFrame({"Sex": ["Girls", "Boys"], "Primary": [R.get("ner_primary_f"), R.get("ner_primary_m")],
                        "Secondary": [R.get("ner_secondary_f"), R.get("ner_secondary_m")]}).melt("Sex", var_name="Level", value_name="Net enrolment %")
    st.plotly_chart(px.bar(gap, x="Level", y="Net enrolment %", color="Sex", barmode="group",
                           title="The retention cliff, by sex"), use_container_width=True)
    if isinstance(C.get("counterexample"), str):
        cx = json.loads(C["counterexample"])
        st.caption(f"Why uncertain: with weights {cx['weights']}, it can be outranked by {', '.join(cx['outranked_by'][:5])}.")

# ------------------------------------------------------------------ scenario
with tab_scen:
    st.subheader("Scenario: close part of the gap to income peers")
    who_s = st.selectbox("Country", names, key="scen_country")
    led = D["ledger"].copy()
    meta = pd.read_csv(config.COUNTRY_META_FILE)[["countrycode", "incomelevelname", "regionname"]] \
        if config.COUNTRY_META_FILE.exists() else pd.DataFrame(columns=["countrycode", "incomelevelname", "regionname"])
    led = led.merge(meta, left_on="iso3", right_on="countrycode", how="left")
    led["gdp_q"] = led["incomelevelname"].fillna(pd.qcut(led["gdp_pc"].rank(method="first"), 5, labels=False).astype(str))
    me = led[led["entity"] == who_s].iloc[0]
    peers = led[led["gdp_q"] == me["gdp_q"]]
    ret = D["retention"].set_index("iso3")
    peer_ws = float(peers["waste_share"].median())
    peer_ner = float(ret.reindex(peers["iso3"])["ner_secondary"].median())
    my_ner = float(ret.loc[me["iso3"], "ner_secondary"]) if me["iso3"] in ret.index else np.nan
    s1, s2 = st.columns(2)
    learn = s1.slider("Close learning gap to peer median (%)", 0, 100, 50)
    retain = s2.slider("Close secondary enrolment gap to peer median (%)", 0, 100, 50)
    new_ws = me["waste_share"] - learn / 100 * max(0.0, me["waste_share"] - peer_ws)
    new_ner = my_ner + retain / 100 * max(0.0, peer_ner - my_ner) if my_ner == my_ner else np.nan
    saved = (me["waste_share"] - new_ws) * me["annual_spend_usd"]
    x1, x2, x3 = st.columns(3)
    x1.metric("Learning waste share", f"{100 * new_ws:.0f}%", f"{100 * (new_ws - me['waste_share']):.0f} pp", delta_color="inverse")
    x2.metric("Spend recovered for learning", num(saved, ",.2f", "$", " bn / yr", 1e9))
    x3.metric("Secondary net enrolment", f"{new_ner:.0f}%" if new_ner == new_ner else "n/a",
              f"+{new_ner - my_ner:.0f} pp" if new_ner == new_ner else None)
    extra_kids = (new_ner - my_ner) / 100 * me["pop_seco"] if new_ner == new_ner and me["pop_seco"] == me["pop_seco"] else np.nan
    if extra_kids == extra_kids:
        st.write(f"About **{extra_kids:,.0f}** more secondary-age children in school.")

    # Re-score and re-prove this country's status with the scenario applied to its components.
    c = cert.reset_index(drop=True).copy()
    i = int(c.index[c["entity"] == who_s][0])
    ratio = new_ws / me["waste_share"] if me["waste_share"] else 1
    ag_raw = 100 - ret.reindex(c["iso3"])["ner_secondary"]   # M6 scales access gap by its min-max span
    ag_span = float(ag_raw.max() - ag_raw.min()) or 100.0
    for suf in ("", "_lo", "_hi"):
        c.loc[i, "learning_gap" + suf] *= ratio
        if my_ner == my_ner and not c.loc[i, "access_gap_missing"]:
            c.loc[i, "access_gap" + suf] = max(0.0, c.loc[i, "access_gap" + suf] - (new_ner - my_ner) / ag_span)
    LO, HI = _scale(c, 1.0)
    out_possible = _query(LO, HI, i, k, "out")[0]
    in_possible = _query(LO, HI, i, k, "in")[0]
    new_status = "certified in" if not out_possible else ("uncertain" if in_possible else "certified out")
    st.write(f"Priority status: **{cert.loc[cert['entity'] == who_s, 'status'].iloc[0]}** today -> **{new_status}** under this scenario "
             f"(re-proved with Z3).")
    st.caption(f"Peers: World Bank income group '{me['gdp_q']}' ({len(peers)} countries). Learning-gap component rescaled proportionally; "
               "access gap shifted by the enrolment change.")

# ------------------------------------------------------------------ method
with tab_method:
    for f in ["evidence.md", "datasheet.md", "model_card.md", "proof_report.md"]:
        p = config.DOCS / f
        if p.exists():
            with st.expander(f):
                st.markdown(p.read_text())
    st.download_button("Download metrics.json", (config.RESULTS / "metrics.json").read_text(), "metrics.json")
