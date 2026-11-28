"""M6 Certified targeting: prove which countries are top-k priorities under uncertainty.

Priority score_i(w) = sum_c w_c * x_ic, components x_ic in [0, 1] (higher = more urgent).
Each x_ic is only known to lie in an interval [lo_ic, hi_ic] (data age, gaps, model
intervals), and the weights w are only known to lie in the ranges in config.SCORE_COMPONENTS
with sum(w) = 1.

Because w >= 0 and the intervals are independent, for a fixed w the worst case for
country i is "i at its lows, everyone else at their highs". So

  i can fall out of the top-k  <=>  exists w in W:  #{j != i : sum_c w_c (hi_jc - lo_ic) > 0} >= k
  i can enter the top-k        <=>  exists w in W:  #{j != i : sum_c w_c (lo_jc - hi_ic) > 0} <= k - 1

Both are linear real arithmetic with a cardinality constraint, which Z3 decides exactly.
  certified in   = cannot fall out     (proof: UNSAT)
  certified out  = cannot enter        (proof: UNSAT)
  uncertain      = both are SAT; the SAT model is a concrete counterexample.

Robustness margin (certified in): the largest factor by which every interval can be
widened around its point value with the certificate still holding.
Data improvement (uncertain): the smallest shrink of that country's own interval that
settles its status, if any.
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd
import z3

from . import config, plots
from .metrics import record

SRC = "Team calculation from M2-M4 outputs; proof by Z3 SMT solver"
COMPS = list(config.SCORE_COMPONENTS)


# ---------------------------------------------------------------- inputs
def _norm(s: pd.Series) -> tuple[float, float]:
    s = s.dropna()
    return float(s.min()), float(s.max()) if len(s) else (0.0, 1.0)


def components() -> pd.DataFrame:
    """Point value and interval per country and component, all scaled to [0, 1]."""
    led = pd.read_parquet(config.PROCESSED / "ledger.parquet")
    led = led.drop(columns=[c for c in led.columns if c.startswith("ner_")])
    ret = pd.read_parquet(config.PROCESSED / "retention.parquet")[["iso3", "ner_secondary", "ner_secondary_f_year"]]
    fc = pd.read_parquet(config.PROCESSED / "forecast.parquet")[["iso3", "ner_sec_2030", "ner_sec_2030_lo", "ner_sec_2030_hi"]]
    d = led.merge(ret, on="iso3", how="left").merge(fc, on="iso3", how="left")
    d = d[d["waste_share"].notna()].copy()  # learning gap is the core signal; no LAYS, no rank

    ref_year = int(d["lays_year"].max())
    age = (ref_year - d["oldest_input_year"].fillna(ref_year - config.MAX_DATA_AGE)).clip(lower=0)
    rel = 0.05 + 0.01 * age                         # 5% base + 1% per year of data age

    ws, ws_lo, ws_hi = d["waste_share"], (d["waste_share"] * (1 - rel)).clip(0, 1), (d["waste_share"] * (1 + rel)).clip(0, 1)
    out = pd.DataFrame({"iso3": d["iso3"].values, "entity": d["entity"].values})

    # learning gap
    out["learning_gap"], out["learning_gap_lo"], out["learning_gap_hi"] = ws.values, ws_lo.values, ws_hi.values
    # children scale: log10(children in school without learning)
    pop = d["school_age_pop"]
    f = lambda w: np.log10((pop * w).clip(lower=1))  # noqa: E731
    out["children_scale"], out["children_scale_lo"], out["children_scale_hi"] = f(ws).values, f(ws_lo).values, f(ws_hi).values
    # access gap (pp)
    sec_age = (ref_year - d["ner_secondary_f_year"]).clip(lower=0).fillna(config.MAX_DATA_AGE)
    ag = 100 - d["ner_secondary"]
    pad = 2 + 0.5 * sec_age
    out["access_gap"], out["access_gap_lo"], out["access_gap_hi"] = ag.values, (ag - pad).clip(0, 100).values, (ag + pad).clip(0, 100).values
    # forecast miss (pp below SDG benchmark in 2030)
    T = config.SDG_SECONDARY_NER_TARGET
    out["forecast_miss"] = (T - d["ner_sec_2030"]).clip(lower=0).values
    out["forecast_miss_lo"] = (T - d["ner_sec_2030_hi"]).clip(lower=0).values
    out["forecast_miss_hi"] = (T - d["ner_sec_2030_lo"]).clip(lower=0).values

    for c in COMPS:  # min-max scale on point values, then clip; missing -> full [0, 1]
        lo_, hi_ = _norm(out[c])
        span = (hi_ - lo_) or 1.0
        for suf in ("", "_lo", "_hi"):
            out[c + suf] = ((out[c + suf] - lo_) / span).clip(0, 1)
        miss = out[c].isna()
        out.loc[miss, c] = 0.5
        out.loc[miss, c + "_lo"], out.loc[miss, c + "_hi"] = 0.0, 1.0
        out[c + "_missing"] = miss
    return out.reset_index(drop=True)


# ---------------------------------------------------------------- solver
def _weights(s: z3.Solver) -> list:
    w = [z3.Real(f"w_{c}") for c in COMPS]
    for wi, c in zip(w, COMPS):
        a, b = config.SCORE_COMPONENTS[c]
        s.add(wi >= a, wi <= b)
    s.add(z3.Sum(w) == 1)
    return w


def _extreme(coef: np.ndarray, maximize: bool) -> np.ndarray:
    """Exact max (or min) of coef . w over {a <= w <= b, sum w = 1}, vectorised over rows.

    Start every weight at its lower bound, then pour the remaining mass into the
    components with the largest (smallest) coefficients first, up to their upper bound.
    """
    bounds = np.array([config.SCORE_COMPONENTS[c] for c in COMPS])
    a, room = bounds[:, 0], bounds[:, 1] - bounds[:, 0]
    rem0 = 1 - a.sum()
    order = np.argsort(-coef if maximize else coef, axis=1)
    val = coef @ a
    rem = np.full(coef.shape[0], rem0)
    for step in range(coef.shape[1]):
        idx = order[:, step]
        add = np.minimum(rem, room[idx])
        val = val + add * coef[np.arange(coef.shape[0]), idx]
        rem = rem - add
    return val


def _query(LO: np.ndarray, HI: np.ndarray, i: int, k: int, mode: str):
    """mode 'out': can i fall out? mode 'in': can i enter? Returns (sat, weights or None).

    Rivals that beat i for every weighting (or for none) are settled exactly by the
    closed-form extremes above; only the rivals whose outcome depends on the weights
    go to Z3. The answer is the same as encoding all rivals in Z3, just faster.
    """
    others = np.array([j for j in range(LO.shape[0]) if j != i])
    diff = (HI[others] - LO[i]) if mode == "out" else (LO[others] - HI[i])
    always = int((_extreme(diff, maximize=False) > 0).sum())
    maybe = diff[(_extreme(diff, maximize=True) > 0) & ~(_extreme(diff, maximize=False) > 0)]
    if mode == "out":
        if always >= k:
            return True, None
        if always + len(maybe) < k:
            return False, None
    else:
        if always > k - 1:
            return False, None
        if not len(maybe):
            return True, None
    s = z3.Solver()
    s.set("timeout", 20000)
    w = _weights(s)
    beats = [z3.If(z3.Sum([float(row[c]) * w[c] for c in range(len(w))]) > 0, 1, 0) for row in maybe]
    total = always + z3.Sum(beats) if beats else z3.IntVal(always)
    s.add(total >= k if mode == "out" else total <= k - 1)
    r = s.check()
    if r == z3.unknown:
        raise RuntimeError(f"Z3 returned unknown for country index {i} ({mode})")
    if r == z3.sat:
        m = s.model()
        return True, np.array([float(m.eval(x, model_completion=True).as_fraction()) for x in w])
    return False, None


def _witness(LO, HI, i, k):
    """Z3 weights that push i out of the top-k (used for the counterexample text)."""
    s = z3.Solver(); w = _weights(s)
    beats = [z3.If(z3.Sum([float((HI[j] - LO[i])[c]) * w[c] for c in range(len(w))]) > 0, 1, 0)
             for j in range(LO.shape[0]) if j != i]
    s.add(z3.Sum(beats) >= k)
    s.check()
    m = s.model()
    return np.array([float(m.eval(x, model_completion=True).as_fraction()) for x in w])


def _scale(df: pd.DataFrame, lam: float, only: int | None = None):
    P = df[COMPS].to_numpy()
    LO, HI = df[[c + "_lo" for c in COMPS]].to_numpy(), df[[c + "_hi" for c in COMPS]].to_numpy()
    if only is None:
        return np.clip(P - lam * (P - LO), 0, 1), np.clip(P + lam * (HI - P), 0, 1)
    LO, HI = LO.copy(), HI.copy()
    LO[only], HI[only] = P[only] - lam * (P[only] - LO[only]), P[only] + lam * (HI[only] - P[only])
    return LO, HI


def certify(df: pd.DataFrame, k: int = config.TOP_K) -> pd.DataFrame:
    LO, HI = _scale(df, 1.0)
    mid_w = np.array([np.mean(config.SCORE_COMPONENTS[c]) for c in COMPS])
    mid_w = mid_w / mid_w.sum()
    df = df.copy()
    df["score"] = df[COMPS].to_numpy() @ mid_w
    df["score_lo_mid_w"], df["score_hi_mid_w"] = LO @ mid_w, HI @ mid_w
    df["point_rank"] = df["score"].rank(ascending=False, method="first").astype(int)

    status, cex = [], []
    for i in range(len(df)):
        can_out, w_out = _query(LO, HI, i, k, "out")
        if not can_out:
            status.append("certified in"); cex.append(None); continue
        can_in, _ = _query(LO, HI, i, k, "in")
        status.append("uncertain" if can_in else "certified out")
        if can_in and w_out is None:  # settled in closed form; any feasible weighting is a witness
            w_out = _witness(LO, HI, i, k)
        if can_in:  # counterexample: the weights and the countries that push i out
            beaters = [df.loc[j, "entity"] for j in range(len(df)) if j != i and (HI[j] - LO[i]) @ w_out > 0]
            cex.append({"weights": dict(zip(COMPS, np.round(w_out, 3).tolist())),
                        "outranked_by": beaters[:k]})
        else:
            cex.append(None)
    df["status"], df["counterexample"] = status, [json.dumps(c) if c else None for c in cex]

    # robustness margin for certified-in: widen all intervals by lam until the proof breaks
    df["robustness_factor"] = np.nan
    for i in df.index[df["status"] == "certified in"]:
        lo, hi = 1.0, 8.0
        L8, H8 = _scale(df, hi)
        if not _query(L8, H8, i, k, "out")[0]:
            df.loc[i, "robustness_factor"] = hi; continue
        for _ in range(8):
            mid = (lo + hi) / 2
            L_, H_ = _scale(df, mid)
            if _query(L_, H_, i, k, "out")[0]:
                hi = mid
            else:
                lo = mid
        df.loc[i, "robustness_factor"] = round(lo, 2)

    # data improvement for uncertain: shrink own interval until status settles
    df["settle_at_own_interval_pct"] = np.nan
    for i in df.index[df["status"] == "uncertain"]:
        L0, H0 = _scale(df, 0.0, only=i)
        L0, H0 = np.where(np.arange(len(df))[:, None] == i, L0, LO), np.where(np.arange(len(df))[:, None] == i, H0, HI)
        if _query(L0, H0, i, k, "out")[0] and _query(L0, H0, i, k, "in")[0]:
            continue  # cannot be settled by own data alone; neighbours' data matter too
        lo, hi = 0.0, 1.0
        for _ in range(7):
            mid = (lo + hi) / 2
            L_, H_ = _scale(df, mid, only=i)
            L_, H_ = np.where(np.arange(len(df))[:, None] == i, L_, LO), np.where(np.arange(len(df))[:, None] == i, H_, HI)
            settled = not _query(L_, H_, i, k, "out")[0] or not _query(L_, H_, i, k, "in")[0]
            lo, hi = (mid, hi) if settled else (lo, mid)
        df.loc[i, "settle_at_own_interval_pct"] = round(100 * lo)
    return df


def monte_carlo_check(df: pd.DataFrame, k: int, n: int = 3000, seed: int = 0) -> dict:
    """Independent sanity check: random weights and values must never contradict a certificate."""
    rng = np.random.default_rng(seed)
    LO, HI = _scale(df, 1.0)
    bounds = np.array([config.SCORE_COMPONENTS[c] for c in COMPS])
    violations, seen_in = 0, np.zeros(len(df), bool)
    tried = 0
    while tried < n:
        w = rng.uniform(bounds[:, 0], bounds[:, 1])
        if abs(w.sum() - 1) > 0.02:
            w = w / w.sum()
            if ((w < bounds[:, 0] - 1e-9) | (w > bounds[:, 1] + 1e-9)).any():
                continue
        tried += 1
        X = rng.uniform(LO, HI)
        top = np.argsort(-(X @ w))[:k]
        seen_in[top] = True
    cert_in = df["status"].eq("certified in").to_numpy()
    cert_out = df["status"].eq("certified out").to_numpy()
    violations = int((cert_out & seen_in).sum())
    always_in = int(cert_in.sum())
    return {"samples": n, "certified_out_seen_in_top_k": violations, "certified_in": always_in}


def build(k: int = config.TOP_K) -> pd.DataFrame:
    t0 = time.time()
    comp = components()
    res = certify(comp, k)
    secs = time.time() - t0
    mc = monte_carlo_check(res, k)
    res = res.sort_values(["status", "score"], key=lambda s: s.map({"certified in": 0, "uncertain": 1, "certified out": 2}) if s.name == "status" else -s)
    cols = ["iso3", "entity", "status", "score", "point_rank", "robustness_factor", "settle_at_own_interval_pct", "counterexample"] + \
           [c + suf for c in COMPS for suf in ("", "_lo", "_hi")] + [c + "_missing" for c in COMPS]
    res[cols].to_parquet(config.PROCESSED / "certified.parquet", index=False)
    payload = {"k": k, "weights": config.SCORE_COMPONENTS, "solver": f"z3 {z3.get_version_string()}",
               "seconds": round(secs, 1), "monte_carlo": mc,
               "countries": json.loads(res[cols[:7]].to_json(orient="records"))}
    (config.RESULTS / "certified_rank.json").write_text(json.dumps(payload, indent=2))

    n_in, n_unc = int((res["status"] == "certified in").sum()), int((res["status"] == "uncertain").sum())
    record("m6_k", k, "count", SRC, "Size of the priority list")
    record("m6_ranked_countries", int(len(res)), "count", SRC, "Countries with a learning-gap value, ranked")
    record("m6_certified_in", n_in, "count", SRC, "Countries proven in the top-k for every weighting and every value in their intervals")
    record("m6_uncertain", n_unc, "count", SRC, "Countries whose top-k membership depends on data or weights")
    record("m6_certified_out", int((res["status"] == "certified out").sum()), "count", SRC, "Countries proven outside the top-k")
    rf = res.loc[res["status"] == "certified in", "robustness_factor"]
    if len(rf):
        record("m6_min_robustness_factor", float(rf.min()), "x", SRC,
               "Smallest factor by which all uncertainty intervals can widen before a certified country could drop out")
    record("m6_solver_seconds", round(secs, 1), "s", SRC, "Wall time of all Z3 proofs")
    write_proof_report(res, payload)
    figures(res, k)
    return res


def write_proof_report(res: pd.DataFrame, p: dict) -> None:
    ins = res[res["status"] == "certified in"]
    unc = res[res["status"] == "uncertain"]
    L = ["# Proof report: certified top-k targeting", "",
         f"Solver: {p['solver']}. k = {p['k']}. All proofs took {p['seconds']} s.", "",
         "## What is proven", "",
         f"For **every** weighting with weights in the ranges below summing to 1, and **every** value of each "
         f"country's components inside its uncertainty interval, the {len(ins)} certified countries are in the top {p['k']}.", "",
         "| Component | Weight range |", "|---|---|"] + [f"| {c} | {a:.2f} - {b:.2f} |" for c, (a, b) in p["weights"].items()] + [
         "", "## What is not proven", "",
         "- That the intervals themselves are right. They come from data age, missing values (full range) and model intervals; see `src/m6_certify.py`.",
         "- Anything about countries without a learning-adjusted years value: they are not ranked.",
         "- Causal effects of any intervention.", "",
         f"## Independent check", "",
         f"Monte Carlo with {p['monte_carlo']['samples']} random weightings and values: certified-out countries seen in a top {p['k']}: "
         f"**{p['monte_carlo']['certified_out_seen_in_top_k']}** (must be 0).", "",
         "## Certified in", "", "| Country | Point rank | Robustness factor |", "|---|---|---|"]
    L += [f"| {r.entity} | {r.point_rank} | {r.robustness_factor:.2f}x |" for r in ins.itertuples()]
    L += ["", "Robustness factor: every interval could be this many times wider and the country would still be proven in.", "",
          "## Uncertain", "", "| Country | Point rank | Settles if own interval shrinks to | Counterexample |", "|---|---|---|---|"]
    for r in unc.itertuples():
        c = json.loads(r.counterexample) if r.counterexample else {}
        settle = f"{r.settle_at_own_interval_pct:.0f}%" if r.settle_at_own_interval_pct == r.settle_at_own_interval_pct else "needs neighbours' data too"
        L.append(f"| {r.entity} | {r.point_rank} | {settle} | weights {c.get('weights')} put it below {', '.join(c.get('outranked_by', [])[:3])}... |")
    (config.DOCS / "proof_report.md").write_text("\n".join(L) + "\n")


def figures(res: pd.DataFrame, k: int) -> None:
    d = res.sort_values("score", ascending=False).head(k + 10).iloc[::-1]
    col = d["status"].map({"certified in": plots.ACCENT, "uncertain": "#d9a03f", "certified out": "#aaaaaa"})
    f, ax = plots.fig(figsize=(6.4, 5))
    y = np.arange(len(d))
    LO = d[[c + "_lo" for c in COMPS]].to_numpy(); HI = d[[c + "_hi" for c in COMPS]].to_numpy()
    mid_w = np.array([np.mean(config.SCORE_COMPONENTS[c]) for c in COMPS]); mid_w /= mid_w.sum()
    ax.hlines(y, LO @ mid_w, HI @ mid_w, color=col, lw=5, alpha=.45)
    ax.scatter(d["score"], y, color=col, s=22, zorder=3)
    ax.set_yticks(y, d["entity"])
    ax.set_xlabel("Priority score (bar = uncertainty at mid weights)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=plots.ACCENT, label="Proven top-%d" % k), Patch(color="#d9a03f", label="Uncertain"),
                       Patch(color="#aaaaaa", label="Proven outside")], loc="lower right", fontsize=8)
    ax.grid(axis="y", visible=False)
    plots.save(f, "m6_certified_rank", SRC, "Where to act first, proven")


if __name__ == "__main__":
    r = build()
    print(r[["entity", "status", "score", "point_rank", "robustness_factor", "settle_at_own_interval_pct"]].head(25).to_string())
    print(json.loads((config.RESULTS / "certified_rank.json").read_text())["monte_carlo"])
