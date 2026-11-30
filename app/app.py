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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib  # noqa: E402

import ui  # noqa: E402

importlib.reload(ui)  # Streamlit reruns this file on each change but keeps imported modules cached; refresh the theme too

st.set_page_config(page_title="LROI: Learning Return on Investment", page_icon=":books:", layout="wide",
                   initial_sidebar_state="collapsed")
ui.inject_css()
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

def mv(name: str) -> str:
    return M.get(name, {}).get("display") or "n/a"


ui.hero(mv("ledger_total_usd_annual"),
        "Demilade Ayeku · Noah Folakemi Oyebola · Ayooluwa Osisanwo &nbsp;·&nbsp; "
        "<a href='https://github.com/Demiladepy/learn2earn' target='_blank'>Code, data and paper</a>")
if SYN:
    st.warning("Running on a synthetic test fixture. These numbers are not findings.")
ui.kpis([
    (f"{mv('roi_median_multiple_lmic')}×", f"what today's spending pays for a year of learning vs the best programmes ({mv('roi_median_bau_cost_per_lays_lmic_usd')} vs {mv('roi_best_buy_cost_per_lays_usd')})"),
    (mv("median_waste_share_pct"), "of school time produces no measured learning in the median country"),
    (f"{mv('m4_countries_off_track')} of {mv('m4_countries_forecast')}", "countries miss the 2030 secondary-enrolment benchmark even at the optimistic end"),
    (mv("m6_proven_top20"), "countries proven top-20 priorities under every weighting and data scenario"),
])

ui.cta([("Vote for Team Oyster", "https://www.10alytics.io/hackathon/vote", True),
        ("Read the paper (PDF)", "app/static/lroi_paper.pdf", False),
        ("Code, notebooks and data", "https://github.com/Demiladepy/learn2earn", False)])
ui.judges([
    ("For data judges", f"Real World Bank data, cross-checked: the case-file learning data match the World Bank formula for "
                        f"{mv('lays_check_countries')} countries, every difference {mv('lays_check_max_abs_diff')} years. Every source and cleaning rule is logged."),
    ("For product judges", "Built for a budget decision. A ministry or funder picks a country and sees what its money buys today, "
                           "what to buy instead, and what changes if it acts. Works on a phone."),
    ("For engineering judges", "One command rebuilds every number from raw files in under five minutes. Solver property tests, "
                               "Z3 proofs and a claim checker that fails if any figure drifts from the code."),
])

meta = pd.read_csv(config.COUNTRY_META_FILE)[["countrycode", "incomelevelname", "regionname"]] \
    if config.COUNTRY_META_FILE.exists() else pd.DataFrame(columns=["countrycode", "incomelevelname", "regionname"])
base = (D["ledger"][["iso3", "entity", "eyrs", "lays", "waste_share", "school_age_pop"]]
        .merge(D["typology"][["iso3", "type"]], on="iso3", how="left"))

tab_story, tab_rank, tab_country, tab_scen, tab_method = st.tabs(
    ["The story", "Where to act first", "Country profile", "Scenario lab", "Method & data"])

# ------------------------------------------------------------------ story
with tab_story:
    ui.finding("Finding 1 · The learning gap",
               f"In the median country, {mv('median_waste_share_pct')} of school time produces no measured learning",
               "Expected years of school count how long children stay in school; learning-adjusted years count what they learn, "
               "against an international benchmark. The darker the country, the more of its schooling is lost.")
    ui.show(ui.world_map(base))
    ui.source("World Bank Human Capital Index 2020 (expected and learning-adjusted years of school); team calculation")

    ui.finding("Finding 2 · Access is not learning",
               "Countries with similar years in school get very different learning from them",
               "Each bubble is a country, sized by its school-age population. On the dotted line every school year becomes a year "
               "of learning; the distance below it is schooling that does not. Colour shows the country type and its fix.")
    ui.show(ui.access_vs_learning(base))
    ui.source("World Bank HCI 2020; case files; typology by team (median split on access gap and learning gap)")

    ui.finding("Finding 3 · The return on the next dollar",
               f"Today's spending pays {mv('roi_median_multiple_lmic')}× the best-buy price for a year of learning",
               f"Public cost of one learning-adjusted year in the 25 largest low and lower-middle income school systems, against "
               f"about {mv('roi_best_buy_cost_per_lays_usd')} for programmes such as targeted instruction and structured lesson plans. "
               "This compares a system's average cost with a programme's marginal cost: it shows where the next dollar buys more.")
    ui.show(ui.cost_per_lays(D["roi"][D["roi"]["incomelevelname"].isin(["Low income", "Lower middle income"])], BEST_BUY_COST_PER_LAYS))
    ui.source("World Bank EdStats and HCI; Angrist et al. 2024 (CGD Working Paper 558); GEEAP 2020 Smart Buys")
    ui.callout(f"<b>Reusable materials, the brief's SDG 12 question.</b> {MATERIALS_NOTE}")

    ui.finding("Finding 4 · Where to act first, proven",
               f"No strict top 10 survives the uncertainty; {mv('m6_proven_top20')} countries are top 20 in every scenario",
               "Each bar spans every rank a country can take for any allowed weighting of the four priority criteria and any value "
               "inside its data uncertainty. The Z3 solver proves these ranges exactly; the diamond is the rank at mid-range weights.")
    ui.show(ui.rank_ranges(cert))
    ui.source("Team calculation from the ledger, retention and forecast modules; bounds proven with the Z3 SMT solver")

    ui.finding("Finding 5 · The retention cliff",
               f"Net enrolment falls by about {mv('median_transition_gap_f_pp')} points for girls and {mv('median_transition_gap_m_pp')} for boys between primary and secondary",
               f"Median drop across countries; the chart shows the 15 steepest cliffs. {mv('oos_total_latest')} children and youth of "
               "primary and secondary age are out of school in the latest data.")
    ui.show(ui.retention_cliff(D["retention"]))
    ui.source("Case files (UIS via Our World in Data): net enrolment by sex; out-of-school counts")

    ui.finding("Finding 6 · Who misses 2030",
               f"{mv('m4_countries_off_track')} of {mv('m4_countries_forecast')} countries miss the benchmark even at the optimistic end",
               f"LightGBM forecasts with conformal 80% intervals; out-of-time error {mv('m4_mae_model_pp')} points against "
               f"{mv('m4_mae_baseline_pp')} for a per-country trend. Shown: the 20 lowest forecasts. Dashed line: "
               f"{config.SDG_SECONDARY_NER_TARGET:.0f}% team benchmark for SDG 4.1. The model is validated up to 12 years ahead; "
               f"{mv('m4_countries_beyond_horizon')} countries need a longer horizon, so their forecasts are indicative.")
    ui.show(ui.forecast_2030(D["forecast"], config.SDG_SECONDARY_NER_TARGET))
    ui.source("Case files (net enrolment by sex), World Bank GDP per capita; LightGBM + MAPIE conformal intervals")

# ------------------------------------------------------------------ ranking
with tab_rank:
    ui.finding("Proven priority", "Where to act first: proven rank ranges under uncertainty",
               "Proven best and worst rank for every country, across every allowed weighting and every value in its uncertainty "
               "range. Status for the top 10: <b>certified in</b> (always top 10), <b>uncertain</b> (depends on data or weights), "
               "<b>certified out</b> (can never reach it).")
    ui.show(ui.rank_ranges(cert, n=30))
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
    rank_txt = (f"Proven rank {int(C['best_rank'])}–{int(C['worst_rank'])}"
                if "worst_rank" in C and C.get("worst_rank") == C.get("worst_rank") else "Rank n/a")
    ttype = str(T.get("type", "n/a"))
    st.markdown(f"<h2 style='margin:.4rem 0 .3rem'>{who}</h2>" + ui.badge(ttype, ui.TYPE_COLORS.get(ttype, "#666"))
                + ui.badge(rank_txt, ui.BLUE), unsafe_allow_html=True)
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
    if bool(F.get("beyond_validated_horizon", False)):
        st.caption(f"The 2030 forecast reaches {int(F['h'])} years past the latest data ({int(F['y0_year'])}), beyond the 12 years the "
                   "model was validated on: treat it as indicative. Its full interval still feeds the proven ranking.")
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
    fig = px.bar(gap, x="Level", y="Net enrolment %", color="Sex", barmode="group",
                 color_discrete_map={"Girls": ui.ORANGE, "Boys": ui.BLUE})
    st.markdown("**The retention cliff, by sex**")
    ui.show(ui._layout(fig, 340))
    if isinstance(C.get("counterexample"), str):
        cx = json.loads(C["counterexample"])
        names_w = {"children_scale": "children affected", "learning_gap": "learning gap", "access_gap": "access gap",
                   "forecast_miss": "2030 shortfall"}
        wtxt = ", ".join(f"{names_w.get(k, k)} {v:.0%}" for k, v in cx["weights"].items())
        st.caption(f"Why its top-10 place is not proven: weighting the criteria as {wtxt} lets "
                   f"{', '.join(cx['outranked_by'][:5])} outrank it.")

# ------------------------------------------------------------------ scenario
with tab_scen:
    ui.finding("Scenario lab", "Close part of the gap to income-group peers",
               "Move the sliders to see learning recovered, children back in school, and the country's priority status re-proved with Z3.")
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
    shift = 0.0
    if my_ner == my_ner and not c.loc[i, "access_gap_missing"]:
        # move the whole interval by the same amount; the point value cannot go below 0
        shift = min((new_ner - my_ner) / ag_span, max(0.0, c.loc[i, "access_gap"]))
    for suf in ("", "_lo", "_hi"):
        c.loc[i, "learning_gap" + suf] *= ratio
        c.loc[i, "access_gap" + suf] -= shift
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
    ui.finding("Method & data", "Every number traces to code and a cited source",
               "Read the research paper below, browse the <a href='https://github.com/Demiladepy/learn2earn' target='_blank'>code and "
               "notebooks</a>, or open the method documents.")
    pages = sorted((Path(__file__).resolve().parent / "static").glob("paper_p*.png"))
    pdf = Path(__file__).resolve().parent / "static" / "lroi_paper.pdf"
    c1, c2 = st.columns([1, 3])
    if pdf.exists():
        c1.download_button("Download the paper (PDF)", pdf.read_bytes(), "LROI_TeamOyster_paper.pdf", mime="application/pdf")
        c2.markdown("<a href='app/static/lroi_paper.pdf' target='_blank'>Open the PDF in a new tab</a>", unsafe_allow_html=True)
    with st.container(height=900, border=True):   # page images load on every device, unlike embedded PDFs
        for pg in pages:
            st.image(str(pg), use_container_width=True)
    for f in ["evidence.md", "datasheet.md", "model_card.md", "proof_report.md"]:
        p = config.DOCS / f
        if p.exists():
            with st.expander(f):
                st.markdown(p.read_text())
    st.download_button("Download metrics.json", (config.RESULTS / "metrics.json").read_text(), "metrics.json")
