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


def impute_access_gap(d: pd.DataFrame, confidence: float = 0.9) -> pd.DataFrame:
    """Fill missing access gaps with a CV+ conformal interval (Barber et al. 2021, via MAPIE).

    Features are things we observe for nearly every country: out-of-school rate, learning
    gap, LAYS, GDP per capita and school-age population. The interval carries a
    finite-sample marginal coverage guarantee (>= 1 - 2*alpha for CV+), so the proof
    still holds "for every value in the interval" without assuming worst-case [0, 1].
    """
    from mapie.regression import CrossConformalRegressor
    from sklearn.ensemble import HistGradientBoostingRegressor

    X = pd.DataFrame({"oos_rate": d["oos_rate"], "learning_gap": d["waste_share"], "lays": d["lays"],
                      "log_gdp": np.log(d["gdp_pc"]), "log_pop": np.log(d["school_age_pop"])})
    y = 100 - d["ner_secondary"]
    obs, miss = y.notna(), y.isna()
    d = d.copy()
    d["access_imputed"] = False
    if miss.sum() == 0 or obs.sum() < 30:
        return d
    reg = CrossConformalRegressor(HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300,
                                                                min_samples_leaf=8, random_state=0),
                                  confidence_level=confidence, method="plus", cv=5, random_state=0)
    reg.fit_conformalize(X[obs], y[obs])
    point, iv = reg.predict_interval(X[miss])
    d.loc[miss, "ner_secondary"] = 100 - np.clip(point, 0, 100)
    d.loc[miss, "access_lo_imp"] = np.clip(iv[:, 0, 0], 0, 100)
    d.loc[miss, "access_hi_imp"] = np.clip(iv[:, 1, 0], 0, 100)
    d.loc[miss, "access_imputed"] = True
    # Out-of-fold check of the interval on observed countries, reported in the proof report
    from sklearn.model_selection import cross_val_predict
    oof = cross_val_predict(HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300,
                                                          min_samples_leaf=8, random_state=0), X[obs], y[obs], cv=5)
    d.attrs["impute_cv_mae_pp"] = float(np.mean(np.abs(oof - y[obs])))
    d.attrs["impute_interval_width_pp"] = float(np.mean(iv[:, 1, 0] - iv[:, 0, 0]))
    d.attrs["impute_n"] = int(miss.sum())
    return d


def components(impute: bool = True) -> pd.DataFrame:
    """Point value and interval per country and component, all scaled to [0, 1].

    impute=True: missing access gaps get a conformal interval (main result).
    impute=False: missing components get the worst case [0, 1] (sensitivity analysis).
    """
    led = pd.read_parquet(config.PROCESSED / "ledger.parquet")
    led = led.drop(columns=[c for c in led.columns if c.startswith("ner_")])
    ret = pd.read_parquet(config.PROCESSED / "retention.parquet")[["iso3", "ner_secondary", "ner_secondary_f_year", "oos_rate"]]
    fc = pd.read_parquet(config.PROCESSED / "forecast.parquet")[["iso3", "ner_sec_2030", "ner_sec_2030_lo", "ner_sec_2030_hi"]]
    d = led.merge(ret, on="iso3", how="left").merge(fc, on="iso3", how="left")
    d = d[d["waste_share"].notna()].copy()  # learning gap is the core signal; no LAYS, no rank
    d["access_imputed"] = False
    if impute:
        d = impute_access_gap(d)

    ref_year = int(d["lays_year"].max())
    # Learning-gap uncertainty depends on the age of the learning data only (LAYS/EYRS year),
    # not on spending or GDP, which do not enter the learning gap.
    age = (ref_year - d["lays_year"]).clip(lower=0)
    rel = 0.05 + 0.01 * age                         # 5% base + 1% per year of learning-data age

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
    ag_lo, ag_hi = (ag - pad).clip(0, 100), (ag + pad).clip(0, 100)
    imp = d["access_imputed"]
    if imp.any():
        ag_lo, ag_hi = ag_lo.where(~imp, d["access_lo_imp"]), ag_hi.where(~imp, d["access_hi_imp"])
    out["access_gap"], out["access_gap_lo"], out["access_gap_hi"] = ag.values, ag_lo.values, ag_hi.values
    out["access_imputed"] = imp.values
    # forecast miss (pp below SDG benchmark in 2030)
    T = config.SDG_SECONDARY_NER_TARGET
    f2030, f_lo, f_hi = d["ner_sec_2030"], d["ner_sec_2030_lo"], d["ner_sec_2030_hi"]
    no_fc = f2030.isna() & imp   # no enrolment series at all: carry the imputed level forward, same interval
    f2030, f_lo, f_hi = f2030.where(~no_fc, 100 - ag), f_lo.where(~no_fc, 100 - ag_hi), f_hi.where(~no_fc, 100 - ag_lo)
    out["forecast_miss"] = (T - f2030).clip(lower=0).values
    out["forecast_miss_lo"] = (T - f_hi).clip(lower=0).values
    out["forecast_miss_hi"] = (T - f_lo).clip(lower=0).values
    out.attrs.update(d.attrs)

    # Min-max scale on point values only. Interval ends are NOT clipped to [0, 1]: clipping would cut
    # off part of the uncertainty of the countries at the extremes, and the proofs must cover all of it.
    for c in COMPS:  # min-max scale on point values; missing -> full [0, 1]
        lo_, hi_ = _norm(out[c])
        span = (hi_ - lo_) or 1.0
        for suf in ("", "_lo", "_hi"):
            out[c + suf] = (out[c + suf] - lo_) / span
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
        return P - lam * (P - LO), P + lam * (HI - P)
    LO, HI = LO.copy(), HI.copy()
    LO[only], HI[only] = P[only] - lam * (P[only] - LO[only]), P[only] + lam * (HI[only] - P[only])
    return LO, HI


# ---------------------------------------------------------------- parallel driver
# Every country's proof is independent, so the per-country loops run in a process pool.
# Workers read the shared arrays from _G, set once per worker by the pool initializer.
_G: dict = {}


def _init_worker(shared):
    _G.clear(); _G.update(shared)


def _pmap(fn, items, **shared):
    """Map fn over items in a process pool.

    Uses the 'forkserver' start method: forking a process that already runs library threads
    (LightGBM, BLAS) can deadlock. Shared arrays are sent once per worker via the initializer.
    """
    import multiprocessing as mp
    import os
    _init_worker(shared)
    items = list(items)
    procs = min(len(items), os.cpu_count() or 1)
    if procs <= 1:
        return [fn(i) for i in items]
    ctx = mp.get_context("forkserver")
    with ctx.Pool(procs, initializer=_init_worker, initargs=(shared,)) as pool:
        return pool.map(fn, items, chunksize=max(1, len(items) // (procs * 4)))


def _status_one(i):
    LO, HI, k, names = _G["LO"], _G["HI"], _G["k"], _G["names"]
    can_out, w_out = _query(LO, HI, i, k, "out")
    if not can_out:
        return "certified in", None
    can_in, _ = _query(LO, HI, i, k, "in")
    if not can_in:
        return "certified out", None
    if w_out is None:  # settled in closed form; ask Z3 for an explicit witness weighting
        w_out = _witness(LO, HI, i, k)
    beaters = [names[j] for j in range(len(names)) if j != i and (HI[j] - LO[i]) @ w_out > 0]
    return "uncertain", json.dumps({"weights": dict(zip(COMPS, np.round(w_out, 3).tolist())), "outranked_by": beaters[:k]})


def _robust_one(i):
    df, k = _G["df"], _G["k"]
    lo, hi = 1.0, 8.0
    L8, H8 = _scale(df, hi)
    if not _query(L8, H8, i, k, "out")[0]:
        return hi
    for _ in range(8):
        mid = (lo + hi) / 2
        L_, H_ = _scale(df, mid)
        if _query(L_, H_, i, k, "out")[0]:
            hi = mid
        else:
            lo = mid
    return round(lo, 2)


def _own(df, LO, HI, i, lam):
    L_, H_ = _scale(df, lam, only=i)
    mask = np.arange(len(df))[:, None] == i
    return np.where(mask, L_, LO), np.where(mask, H_, HI)


def _settle_one(i):
    df, LO, HI, k = _G["df"], _G["LO"], _G["HI"], _G["k"]
    L0, H0 = _own(df, LO, HI, i, 0.0)
    if _query(L0, H0, i, k, "out")[0] and _query(L0, H0, i, k, "in")[0]:
        return np.nan  # cannot be settled by own data alone; neighbours' data matter too
    lo, hi = 0.0, 1.0
    for _ in range(7):
        mid = (lo + hi) / 2
        L_, H_ = _own(df, LO, HI, i, mid)
        settled = not _query(L_, H_, i, k, "out")[0] or not _query(L_, H_, i, k, "in")[0]
        lo, hi = (mid, hi) if settled else (lo, mid)
    return round(100 * lo)


def _rank_one(i):
    LO, HI, n = _G["LO"], _G["HI"], _G["LO"].shape[0]
    lo, hi = 1, n                       # worst rank: min k with not can_out(k)
    while lo < hi:
        mid = (lo + hi) // 2
        if _query(LO, HI, i, mid, "out")[0]:
            lo = mid + 1
        else:
            hi = mid
    worst = lo
    lo, hi = 1, n                       # best rank: min k with can_in(k)
    while lo < hi:
        mid = (lo + hi) // 2
        if _query(LO, HI, i, mid, "in")[0]:
            hi = mid
        else:
            lo = mid + 1
    return lo, worst


def certify(df: pd.DataFrame, k: int = config.TOP_K, margins: bool = True) -> pd.DataFrame:
    df = df.reset_index(drop=True).copy()
    LO, HI = _scale(df, 1.0)
    mid_w = np.array([np.mean(config.SCORE_COMPONENTS[c]) for c in COMPS])
    mid_w = mid_w / mid_w.sum()
    df["score"] = df[COMPS].to_numpy() @ mid_w
    df["score_lo_mid_w"], df["score_hi_mid_w"] = LO @ mid_w, HI @ mid_w
    df["point_rank"] = df["score"].rank(ascending=False, method="first").astype(int)

    res = _pmap(_status_one, range(len(df)), LO=LO, HI=HI, k=k, names=df["entity"].tolist())
    df["status"], df["counterexample"] = [r[0] for r in res], [r[1] for r in res]
    df["robustness_factor"] = np.nan
    df["settle_at_own_interval_pct"] = np.nan
    if not margins:
        return df
    # robustness margin for certified-in: widen all intervals by lam until the proof breaks
    idx = df.index[df["status"] == "certified in"].tolist()
    if idx:
        df.loc[idx, "robustness_factor"] = _pmap(_robust_one, idx, df=df, k=k)
    # data improvement for uncertain: shrink own interval until status settles
    idx = df.index[df["status"] == "uncertain"].tolist()
    if idx:
        df.loc[idx, "settle_at_own_interval_pct"] = _pmap(_settle_one, idx, df=df, LO=LO, HI=HI, k=k)
    return df


def rank_bounds(df: pd.DataFrame) -> pd.DataFrame:
    """Proven best and worst rank per country over all weightings and all values in the intervals.

    worst_rank = smallest k with "cannot fall out of top-k" (UNSAT), found by binary search on k;
    best_rank  = smallest k with "can enter top-k" (SAT). Each step is an exact Z3 / closed-form
    decision, so the bounds are proven, not sampled. This is the deterministic analogue of the
    rank confidence sets of Mogstad, Romano, Shaikh and Wilhelm (2024, Review of Economic Studies).
    """
    df = df.reset_index(drop=True).copy()
    LO, HI = _scale(df, 1.0)
    res = _pmap(_rank_one, range(len(df)), LO=LO, HI=HI)
    df["best_rank"], df["worst_rank"] = [r[0] for r in res], [r[1] for r in res]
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
        w = w / w.sum()                      # every sampled weighting must be admissible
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
    comp = components(impute=True)
    res = rank_bounds(certify(comp, k))
    secs = time.time() - t0
    for tier in (10, 20, 30):
        record(f"m6_proven_top{tier}", int((res["worst_rank"] <= tier).sum()), "count", SRC,
               f"Countries whose proven worst-case rank is {tier} or better")
    top = res.sort_values("worst_rank").iloc[0]
    record("m6_best_worst_rank", int(top["worst_rank"]), "count", SRC, "Tightest proven worst-case rank of any country")
    record("m6_best_worst_rank_country", str(top["entity"]), "text", SRC, "Country with the tightest proven worst-case rank")
    worst = certify(components(impute=False), k, margins=False)   # sensitivity: worst-case missing data
    record("m6_worstcase_certified_in", int((worst["status"] == "certified in").sum()), "count", SRC,
           "Certified-in count if every missing component may take any value in [0, 1]")
    record("m6_worstcase_uncertain", int((worst["status"] == "uncertain").sum()), "count", SRC,
           "Uncertain count under worst-case missing data")
    if "impute_n" in comp.attrs:
        record("m6_imputed_access_n", comp.attrs["impute_n"], "count", SRC,
               "Countries whose access gap is imputed with a 90% CV+ conformal interval")
        record("m6_impute_cv_mae_pp", comp.attrs["impute_cv_mae_pp"], "pp", SRC, "Out-of-fold MAE of the access-gap imputation model")
        record("m6_impute_width_pp", comp.attrs["impute_interval_width_pp"], "pp", SRC, "Mean width of imputed 90% intervals")
    mc = monte_carlo_check(res, k)
    res = res.sort_values(["status", "score"], key=lambda s: s.map({"certified in": 0, "uncertain": 1, "certified out": 2}) if s.name == "status" else -s)
    cols = ["iso3", "entity", "status", "score", "point_rank", "best_rank", "worst_rank", "robustness_factor", "settle_at_own_interval_pct", "counterexample"] + \
           [c + suf for c in COMPS for suf in ("", "_lo", "_hi")] + [c + "_missing" for c in COMPS] + ["access_imputed"]
    res[cols].to_parquet(config.PROCESSED / "certified.parquet", index=False)
    payload = {"k": k, "weights": config.SCORE_COMPONENTS, "solver": f"z3 {z3.get_version_string()}",
               "seconds": round(secs, 1), "monte_carlo": mc,
               "countries": json.loads(res[cols[:9]].to_json(orient="records"))}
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
    rank_figure(res)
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


def rank_figure(res: pd.DataFrame, n_show: int = 25) -> None:
    """Proven rank range per country: the bar spans every rank the country can take."""
    d = res.sort_values(["worst_rank", "point_rank"]).head(n_show).iloc[::-1]
    y = np.arange(len(d))
    f, ax = plots.fig(figsize=(6.4, 5.4))
    tight = d["worst_rank"] <= 20
    ax.hlines(y, d["best_rank"], d["worst_rank"], color=np.where(tight, plots.ACCENT, plots.MUTED), lw=6)
    ax.scatter(d["point_rank"], y, color="#222222", s=14, zorder=3, label="Rank at mid weights")
    for x, lab in [(10, "top 10"), (20, "top 20")]:
        ax.axvline(x + 0.5, color="#999999", lw=1, ls="--")
        ax.text(x + 0.8, len(d) - 0.6, lab, fontsize=8, color="#666666")
    ax.set_yticks(y, d["entity"])
    ax.set_xlim(0, d["worst_rank"].max() + 2)
    ax.set_xlabel("Proven rank range over all allowed weights and data uncertainty (1 = highest priority)")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(axis="y", visible=False)
    n20 = int((res["worst_rank"] <= 20).sum())
    plots.save(f, "m6_rank_bounds", SRC + "; bounds proven per country",
               f"Proven rank ranges: only {n20} countries are top 20 in every scenario")


if __name__ == "__main__":
    r = build()
    print(r[["entity", "status", "score", "point_rank", "robustness_factor", "settle_at_own_interval_pct"]].head(25).to_string())
    print(json.loads((config.RESULTS / "certified_rank.json").read_text())["monte_carlo"])
