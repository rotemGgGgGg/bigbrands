"""ML LAB 4 - after ml_lab3 killed the 30-minute book (4 of 12: 94 % longs, always-long did better, 2022-25 negative) the
model still knew something (AUC z +6 NQ, +3.8 ES). Two new books, written down BEFORE any real run, judged by the SAME
twelve checks and verdict rule as ml_lab3 (30 min, top 5 %, quarterly, seed 0):
  A  debias   the label is "the next 30 minutes beat the usual drift for this time of day" (the drift measured in each
              training window only), so the model can no longer score by learning that NQ rises
  B  cross    A + the other market's features: on NQ the ES moves (5 / 15 / 30 / 60 min, since 09:30, vs VWAP, vs
              yesterday's range) and NQ minus ES over 15 / 30 / 60 min; on ES the same from NQ
Two books = two tries; neither is re-chosen after the run.
  C  median   (added after A's real run, try 3 of the family) A's label used the MEAN drift; NQ's 30-minute moves are
              skewed, so 'beats the mean' was true 57 % of the time, the model sat at P 0.58 and A stayed 96 % long. C
              uses the MEDIAN drift of the training window: exactly half the labels are 1, so long and short compete. A third idea (the model as a filter on RDM / Noise Band trades)
comes after these. Controls on random-walk data (noise and a planted edge) before the real run: see the README.
    python pipe\\ml_lab4.py NQ debias      -> pipe\\out\\ml_lab4_debias_NQ.md
    python pipe\\ml_lab4.py NQ cross       -> pipe\\out\\ml_lab4_cross_NQ.md
"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import ml_lab, ml_lab3 as L
OTHER = dict(NQ="ES", ES="NQ"); COLS = ["r5", "r15", "r30", "r60", "since930", "d_vwap", "d_pdh", "d_pdl"]
_orig, _cache = ml_lab.build, {}


def cross_build(mk, horizons=(30,), extras=False):
    D = _orig(mk, horizons=horizons, extras=extras)
    if mk not in OTHER: return D
    o = OTHER[mk]
    if o not in _cache: _cache[o] = _orig(o, horizons=(30,), extras=False)[["d", "m"] + COLS]
    X = _cache[o].rename(columns={c: "o_" + c for c in COLS})
    D = D.merge(X, on=["d", "m"], how="inner").reset_index(drop=True)
    # inner, not left: on the fake data the other market started two years later and the gap itself (NaN = early years)
    # let the model learn the era's drift - 82 % longs and a planted edge lost (7 of 11). Only shared minutes are kept.
    for k in ("r15", "r30", "r60"): D["rel_" + k] = D[k] - D["o_" + k]     # both scaled by their own yesterday's range
    return D


if __name__ == "__main__":
    mk = sys.argv[1] if len(sys.argv) > 1 else "NQ"; mode = sys.argv[2] if len(sys.argv) > 2 else "debias"
    if mode not in ("debias", "cross", "median"): sys.exit("mode: debias, cross or median")
    L.DEBIAS = "median" if mode == "median" else True; L.TAG = f"ml_lab4_{mode}"
    if mode == "cross": ml_lab.build = cross_build
    L.run(mk)
