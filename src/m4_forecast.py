"""M4 Predictive model: secondary net enrolment in 2030, on or off track.

Design
- Training pairs: (country, origin year t, horizon h) -> secondary NER at t+h,
  features observed at or before t only (no leakage).
- Model: LightGBM, monotone increasing in current level and in GDP per capita.
  Quantile models (10th, 90th percentile, unconstrained) give the interval M6 uses.
- Baseline: each country's own linear trend (last 10 observations up to t), else last value.
- Validation: out-of-time. Train on target years <= SPLIT_YEAR, test on target years
  > SPLIT_YEAR + 2 whose origin is <= SPLIT_YEAR (a true forecast).
- Drivers: LightGBM TreeSHAP contributions (pred_contrib) on the 2030 predictions.
"""
from __future__ import annotations

import json

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import config, plots
from .metrics import record
from .snapshot import load_panel

SRC = "Case files (UIS via OWID net enrolment), WDI GDP per capita; LightGBM model by team"
SPLIT_YEAR = 2014
MAX_H = 12
FEATURES = ["y0", "h", "trend5", "ner_primary0", "gpi0", "log_gdp0", "y0_year"]
MONO = {"y0": 1, "log_gdp0": 1}
PARAMS = dict(n_estimators=400, learning_rate=0.04, num_leaves=15, min_child_samples=10,
              subsample=0.8, subsample_freq=1, colsample_bytree=0.9, verbose=-1, random_state=0)


def _country_series(p: pd.DataFrame) -> pd.DataFrame:
    p = p.copy()
    p["y"] = p[["ner_secondary_f", "ner_secondary_m"]].mean(axis=1)
    p["ner_primary"] = p[["ner_primary_f", "ner_primary_m"]].mean(axis=1)
    p["gpi"] = p["ner_secondary_f"] / p["ner_secondary_m"]
    p["log_gdp"] = np.log(p["gdp_pc"]) if "gdp_pc" in p else np.nan
    return p[["iso3", "entity", "year", "y", "ner_primary", "gpi", "log_gdp"]].sort_values(["iso3", "year"])


def _origin_features(g: pd.DataFrame, t: int) -> dict | None:
    hist = g[g["year"] <= t]
    obs = hist.dropna(subset=["y"])
    if obs.empty or obs["year"].iloc[-1] != t:
        return None
    last = lambda c: hist[c].dropna().iloc[-1] if hist[c].notna().any() else np.nan  # noqa: E731
    recent = obs[obs["year"] >= t - 5]
    trend = np.polyfit(recent["year"], recent["y"], 1)[0] if len(recent) >= 3 else np.nan
    return dict(y0=obs["y"].iloc[-1], trend5=trend, ner_primary0=last("ner_primary"),
                gpi0=last("gpi"), log_gdp0=last("log_gdp"), y0_year=t)


def _baseline(g: pd.DataFrame, t: int, target_year: int) -> float:
    obs = g[(g["year"] <= t)].dropna(subset=["y"]).tail(10)
    if len(obs) >= 3:
        a, b = np.polyfit(obs["year"], obs["y"], 1)
        return float(np.clip(a * target_year + b, 0, 100))
    return float(obs["y"].iloc[-1]) if len(obs) else np.nan


def make_pairs(s: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for iso, g in s.groupby("iso3"):
        obs = g.dropna(subset=["y"])
        years = obs["year"].tolist()
        for t in years:
            feats = _origin_features(g, t)
            if feats is None:
                continue
            for _, r in obs[(obs["year"] > t) & (obs["year"] <= t + MAX_H)].iterrows():
                rows.append({"iso3": iso, **feats, "h": r["year"] - t, "target_year": r["year"], "y": r["y"],
                             "baseline": _baseline(g, t, r["year"])})
    return pd.DataFrame(rows)


def _fit(X, y, alpha=None):
    kw = dict(PARAMS)
    if alpha is None:
        kw["monotone_constraints"] = [MONO.get(f, 0) for f in FEATURES]
    else:  # LightGBM does not support monotone constraints with the quantile objective
        kw.update(objective="quantile", alpha=alpha)
    return lgb.LGBMRegressor(**kw).fit(X, y)


def build() -> pd.DataFrame:
    s = _country_series(load_panel())
    pairs = make_pairs(s)
    if pairs.empty:
        raise RuntimeError("No training pairs: secondary net enrolment has too few observations")

    train = pairs[pairs["target_year"] <= SPLIT_YEAR]
    test = pairs[(pairs["y0_year"] <= SPLIT_YEAR) & (pairs["target_year"] > SPLIT_YEAR + 2)]
    m = _fit(train[FEATURES], train["y"])
    pred = np.clip(m.predict(test[FEATURES]), 0, 100)
    mae_model = float(np.mean(np.abs(pred - test["y"])))
    bmask = test["baseline"].notna()
    mae_base = float(np.mean(np.abs(test.loc[bmask, "baseline"] - test.loc[bmask, "y"])))
    lo_v, hi_v = _fit(train[FEATURES], train["y"], .1).predict(test[FEATURES]), _fit(train[FEATURES], train["y"], .9).predict(test[FEATURES])
    coverage = float(np.mean((test["y"] >= lo_v) & (test["y"] <= hi_v)))

    # Final models on all pairs; forecast 2030 from each country's latest observation.
    m_all = _fit(pairs[FEATURES], pairs["y"])
    q_lo, q_hi = _fit(pairs[FEATURES], pairs["y"], .1), _fit(pairs[FEATURES], pairs["y"], .9)
    rows = []
    for iso, g in s.groupby("iso3"):
        obs = g.dropna(subset=["y"])
        if obs.empty:
            continue
        t = int(obs["year"].iloc[-1])
        f = _origin_features(g, t)
        f["h"] = config.FORECAST_YEAR - t
        rows.append({"iso3": iso, "entity": g["entity"].iloc[0], **f,
                     "baseline_2030": _baseline(g, t, config.FORECAST_YEAR)})
    fc = pd.DataFrame(rows)
    X = fc[FEATURES]
    fc["ner_sec_2030"] = np.clip(m_all.predict(X), 0, 100)
    fc["ner_sec_2030_lo"] = np.clip(np.minimum(q_lo.predict(X), fc["ner_sec_2030"]), 0, 100)
    fc["ner_sec_2030_hi"] = np.clip(np.maximum(q_hi.predict(X), fc["ner_sec_2030"]), 0, 100)
    fc["on_track"] = fc["ner_sec_2030"] >= config.SDG_SECONDARY_NER_TARGET
    fc["status"] = np.select(
        [fc["ner_sec_2030_lo"] >= config.SDG_SECONDARY_NER_TARGET, fc["ner_sec_2030_hi"] < config.SDG_SECONDARY_NER_TARGET],
        ["on track", "off track"], "uncertain")
    contrib = m_all.predict(X, pred_contrib=True)[:, :-1]
    for i, feat in enumerate(FEATURES):
        fc[f"shap_{feat}"] = contrib[:, i]
    fc.to_parquet(config.PROCESSED / "forecast.parquet", index=False)

    shap_imp = {f: float(np.abs(contrib[:, i]).mean()) for i, f in enumerate(FEATURES)}
    card = dict(train_pairs=int(len(train)), test_pairs=int(len(test)), mae_model=mae_model, mae_baseline=mae_base,
                interval_coverage_80=coverage, shap_mean_abs=shap_imp, split_year=SPLIT_YEAR)
    (config.PROCESSED / "model_eval.json").write_text(json.dumps(card, indent=2))
    write_model_card(card, fc)

    record("m4_mae_model_pp", mae_model, "pp", SRC, f"Out-of-time MAE, target years > {SPLIT_YEAR + 2}, percentage points")
    record("m4_mae_baseline_pp", mae_base, "pp", SRC, "Same test set, per-country linear trend baseline")
    record("m4_interval_coverage_pct", 100 * coverage, "%", SRC, "Share of test values inside the 10-90% interval (target 80%)")
    record("m4_countries_off_track", int((fc["status"] == "off track").sum()), "count", SRC,
           f"Upper 90% bound of 2030 secondary NER below {config.SDG_SECONDARY_NER_TARGET:.0f}%")
    record("m4_countries_forecast", int(len(fc)), "count", SRC, "Countries with a 2030 forecast")
    figures(fc, shap_imp)
    return fc


def write_model_card(c: dict, fc: pd.DataFrame) -> None:
    better = c["mae_model"] < c["mae_baseline"]
    L = ["# Model card: M4 secondary enrolment forecast", "",
         "**Task.** Predict secondary net enrolment rate (mean of girls and boys) in 2030 per country, "
         f"and classify on/off track against a {config.SDG_SECONDARY_NER_TARGET:.0f}% team benchmark for SDG 4.1.", "",
         "**Data.** Case file `gender_edu_gap.csv` (UIS via OWID), WDI GDP per capita. Countries only.", "",
         f"**Model.** LightGBM regressor, monotone increasing in current enrolment and GDP per capita. "
         f"Features: {', '.join(FEATURES)}. Quantile models (alpha 0.1, 0.9) for an 80% interval.", "",
         f"**Validation.** Out-of-time: trained on target years <= {c['split_year']}, tested on target years > "
         f"{c['split_year'] + 2} with origin <= {c['split_year']}. Train pairs {c['train_pairs']}, test pairs {c['test_pairs']}.", "",
         "| Metric | Value |", "|---|---|",
         f"| MAE, model (pp) | {c['mae_model']:.2f} |",
         f"| MAE, linear-trend baseline (pp) | {c['mae_baseline']:.2f} |",
         f"| 80% interval coverage | {c['interval_coverage_80']:.0%} |", "",
         f"**Verdict.** {'The model beats' if better else 'The model does NOT beat'} the baseline on held-out years. "
         + ("" if better else "We report the baseline as the primary forecast and the model as a sensitivity check."), "",
         "**Drivers (mean |SHAP|, pp).** " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(c["shap_mean_abs"].items(), key=lambda x: -x[1])), "",
         "**Limits.** Sparse yearly coverage; countries with fewer than 2 observations get no forecast. "
         "Net enrolment does not measure completion or learning. The 90% benchmark is a team choice, not a UN threshold.", ""]
    (config.DOCS / "model_card.md").write_text("\n".join(L))


def figures(fc: pd.DataFrame, imp: dict) -> None:
    names = {"y0": "Current enrolment", "h": "Years to 2030", "trend5": "5-year trend", "ner_primary0": "Primary enrolment",
             "gpi0": "Gender parity", "log_gdp0": "GDP per capita (log)", "y0_year": "Year of last data"}
    k = sorted(imp, key=imp.get)
    f, ax = plots.fig(figsize=(5.6, 3.2))
    ax.barh([names[x] for x in k], [imp[x] for x in k], color=plots.ACCENT)
    ax.set_xlabel("Mean |SHAP| contribution, percentage points")
    ax.grid(axis="y", visible=False)
    plots.save(f, "m4_shap_drivers", SRC, "What drives 2030 secondary enrolment")

    d = fc.sort_values("ner_sec_2030").head(20)
    f, ax = plots.fig(figsize=(6.4, 4.6))
    y = np.arange(len(d))
    ax.hlines(y, d["ner_sec_2030_lo"], d["ner_sec_2030_hi"], color=plots.MUTED, lw=4)
    ax.scatter(d["y0"], y, color="#888888", s=14, label="Latest observed", zorder=3)
    ax.scatter(d["ner_sec_2030"], y, color=plots.WARN, s=18, label="2030 forecast", zorder=4)
    ax.axvline(config.SDG_SECONDARY_NER_TARGET, color="#333333", ls="--", lw=1)
    ax.set_yticks(y, d["entity"])
    ax.set_xlabel("Secondary net enrolment, % (bar = 80% interval)")
    ax.legend(loc="lower right")
    ax.grid(axis="y", visible=False)
    plots.save(f, "m4_who_misses_2030", SRC, "Who misses 2030: lowest forecast secondary enrolment")


if __name__ == "__main__":
    fc = build()
    print(json.loads((config.PROCESSED / "model_eval.json").read_text()))
    print(fc["status"].value_counts())
