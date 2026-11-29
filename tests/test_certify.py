"""Property tests for the M6 decision procedure.   python -m pytest tests/ -q

1. Soundness of UNSAT: if Z3 says "i cannot fall out of the top k", no sampled weighting
   (with every rival at its high and i at its low) may put k rivals above i.
2. Validity of SAT witnesses: when Z3 returns weights, they must be admissible and
   actually push i out.
3. The closed-form extreme of a linear function over the weight polytope matches an LP.
"""
import numpy as np
import pytest
from scipy.optimize import linprog

from src import config, m6_certify as m

BOUNDS = np.array([config.SCORE_COMPONENTS[c] for c in m.COMPS])


def _random_weights(rng, n):
    out = []
    while len(out) < n:
        w = rng.dirichlet(np.ones(len(BOUNDS)))
        if ((w >= BOUNDS[:, 0] - 1e-12) & (w <= BOUNDS[:, 1] + 1e-12)).all():
            out.append(w)
    return np.array(out)


@pytest.mark.parametrize("seed", range(12))
def test_out_query_sound_and_witness_valid(seed):
    rng = np.random.default_rng(seed)
    n, k = 14, 4
    P = rng.uniform(0, 1, (n, len(BOUNDS)))
    half = rng.uniform(0, .15, P.shape)
    LO, HI = np.clip(P - half, 0, 1), np.clip(P + half, 0, 1)
    W = _random_weights(rng, 4000)
    for i in range(n):
        sat, w = m._query(LO, HI, i, k, "out")
        diffs = np.delete(HI, i, 0) - LO[i]
        sampled_out = ((W @ diffs.T) > 0).sum(axis=1).max() >= k
        if not sat:
            assert not sampled_out, f"Z3 said UNSAT but sampling found a counterexample (i={i})"
        if sat and w is not None:
            assert abs(w.sum() - 1) < 1e-9 and (w >= BOUNDS[:, 0] - 1e-9).all() and (w <= BOUNDS[:, 1] + 1e-9).all()
            assert ((diffs @ w) > 0).sum() >= k, "Z3 witness does not push i out"


@pytest.mark.parametrize("seed", range(5))
def test_extreme_matches_lp(seed):
    rng = np.random.default_rng(100 + seed)
    coef = rng.normal(size=(20, len(BOUNDS)))
    for maximize in (True, False):
        ours = m._extreme(coef, maximize)
        for r, c in enumerate(coef):
            res = linprog(-c if maximize else c, A_eq=np.ones((1, len(c))), b_eq=[1], bounds=BOUNDS.tolist())
            lp = -res.fun if maximize else res.fun
            assert abs(ours[r] - lp) < 1e-9


def test_scale_keeps_full_intervals():
    """Interval ends outside [0, 1] (countries at the extremes) must not be cut off."""
    import pandas as pd
    df = pd.DataFrame({c + s: [v] for c in m.COMPS for s, v in (("", 1.0), ("_lo", 0.9), ("_hi", 1.1))})
    LO, HI = m._scale(df, 1.0)
    assert np.allclose(LO, 0.9) and np.allclose(HI, 1.1)
