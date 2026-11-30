"""Confirmation of the PSP factory's leads on years the factory never saw (2012-2019). Nothing is chosen here.

Fixed before this run (from psp_factory.py, chosen on 2020-23, seen on 2024-25):
  A = ('any',  '1', 'ema', 'am', '15:45')   +0.246R (t 1.69) 2020-23, +0.259R (t 1.39) 2024-25
  B = ('asia', '2', 'ema', 'am', '3R')       +0.052R (t 0.61) 2020-23, +0.289R (t 2.29) 2024-25   (secondary)
For each: the real result 2012-19, the same setups WITHOUT PSP, and 20 NULL runs (ES from random days = fake PSP at
the same frequency). p = share of null runs at least as good as the real one.
PASS = avgR > 0, daily t >= 2.0, above the no-PSP twin, and p <= 0.05.

    python multi\\histdata_npz.py SPXUSD ES      (again, so ES covers 2012-2025)
    python dfr\\psp_confirm.py
"""
import os, numpy as np, pandas as pd
import tb_pda as TB
import psp as PS
import psp_factory as F

COMBOS = {"A": ("any", "1", "ema", "am", "15:45"), "B": ("asia", "2", "ema", "am", "3R")}
Y0, Y1, NNULL = 2012, 2019, 20


def run(days, prevs, E20, P, combo):
    loc, psp, conf, win, tgt = combo; rows = []
    for s, p, e20, m in zip(days, prevs, E20, P):
        rows += [(s["d"], r) for r in F.trades(s, e20, F.setups(s, p, loc), m, psp, conf, win, tgt)]
    return F.stat(rows, Y0, Y1)


if __name__ == "__main__":
    import dfr_zones as DZ
    S = DZ.load(); TB.prep(S, {})
    DZ.SYMBOL = "ES"; E = {str(x["d"].date()): x for x in DZ.load()}
    idx = [k for k, s in enumerate(S) if str(s["d"].date()) in E and k > 0 and Y0 <= s["d"].year <= Y1]
    if len(idx) < 500: raise SystemExit(f"only {len(idx)} days with NQ and ES in {Y0}-{Y1}: rerun  python multi\\histdata_npz.py SPXUSD ES  with the 2012-2019 zips")
    days, prevs = [S[k] for k in idx], [S[k - 1] for k in idx]
    c_all = np.concatenate([PS.five(s)[3] for s in days]); e_all = F.ema_prev(c_all)
    E20 = [e_all[276 * q:276 * (q + 1)] for q in range(len(days))]
    Preal = [PS.psp_mask(PS.five(s), PS.five(E[str(s["d"].date())])) for s in days]
    keys = [str(s["d"].date()) for s in days]
    print(f"{len(days)} days with NQ and ES, {Y0}-{Y1} (never used to choose anything)\n")
    for name, combo in COMBOS.items():
        real = run(days, prevs, E20, Preal, combo)
        none = run(days, prevs, E20, Preal, (combo[0], "none") + combo[2:])
        nulls = []
        for q in range(NNULL):
            rng = np.random.default_rng(100 + q)
            Pn = [PS.psp_mask(PS.five(s), PS.five(E[keys[rng.integers(len(keys))]])) for s in days]
            nulls.append(run(days, prevs, E20, Pn, combo)[2])
        nulls = np.array([x for x in nulls if not np.isnan(x)])
        p = float((nulls >= real[2]).mean()) if len(nulls) and not np.isnan(real[2]) else np.nan
        ok = real[2] > 0 and real[3] >= 2.0 and real[2] > none[2] and p <= 0.05
        print(f"{name} {combo}")
        print(f"   REAL    {real[0]:5d} trades  win {real[1]:5.1f}%  {real[2]:+.3f}R  t {real[3]:5.2f}")
        print(f"   no PSP  {none[0]:5d} trades  win {none[1]:5.1f}%  {none[2]:+.3f}R  t {none[3]:5.2f}")
        print(f"   NULL    {NNULL} runs: mean {nulls.mean():+.3f}R, best {nulls.max():+.3f}R  ->  p = {p:.2f}")
        print(f"   {'PASS - a real candidate' if ok else 'FAIL on unseen years'}\n")
