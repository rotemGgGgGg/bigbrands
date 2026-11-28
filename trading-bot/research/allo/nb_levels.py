"""Noise Band entries (allo's settings) with allo's levels as profit TARGETS.
Momentum makes money on NQ and fading levels loses, so the levels are used where price is likely to stall: as exits.

Variants (chosen on 2011-19 only, 2020-26 judges):
  base       : Noise Band as is (checkpoint stops, flat 15:45)
  first lvl  : + take profit at the first level beyond the entry in the trade direction (limit order, any minute)
  lvl >= x   : + take profit at the first level at least x band-deviations away (x = 0.5, 1, 2)
Levels: blue (previous close), IV Walls, Omega walls, 10AM Dist levels (after 10:00), 4H EQ - all of indicators.py.

    python allo/nb_levels.py
"""
import numpy as np, pandas as pd
import noise_band as nb, indicators as ind

KINDS = ("blue", "ivwalls", "omega", "am10", "eq4h")


def run(D, ctx, min_dev=None):
    res = []
    for i in range(25, len(D)):
        d, o, h, l, c, v = D[i]; op = o[0]; pc = D[i - 1][4][-1]
        sig = np.mean([np.abs(D[j][4] / D[j][1][0] - 1) for j in range(i - nb.N, i)], 0)
        up = max(op, pc) * (1 + sig); lo = min(op, pc) * (1 - sig); dev = op * sig
        L = [] if min_dev is None else [((a_ + b_) / 2, s, e) for k in KINDS for a_, b_, s, e in ind.levels(ctx, i, k)]
        pos = 0; entry = stop = tgt = 0.0; pnl = 0.0; t_last = 30
        def walk(t0, t1):                                    # minute-level target check between checkpoints
            nonlocal pos, pnl
            if not pos or tgt is None: return
            for m in range(t0, t1):
                if (pos == 1 and h[m] >= tgt) or (pos == -1 and l[m] <= tgt):
                    pnl += pos * (tgt - entry) - nb.COST; pos = 0; return
        for t in range(30, nb.EXIT + 1, 30):
            walk(t_last, t); t_last = t; px = c[t - 1]
            if pos and ((pos == 1 and px <= stop) or (pos == -1 and px >= stop)):
                pnl += pos * (px - entry) - nb.COST; pos = 0
            if not pos and t <= nb.EXIT - 15:
                want = 1 if px > up[t - 1] else (-1 if px < lo[t - 1] else 0)
                if want:
                    pos, entry = want, px
                    stop = entry - 0.25 * dev[t - 1] if pos == 1 else entry + 1.5 * dev[t - 1]
                    tgt = None
                    if min_dev is not None:
                        cand = [x for x, s, e in L if s <= t < e and (x - entry) * pos >= min_dev * dev[t - 1]]
                        if cand: tgt = min(cand) if pos == 1 else max(cand)
        walk(t_last, nb.EXIT)
        if pos: pnl += pos * (c[nb.EXIT - 1] - entry) - nb.COST
        res.append((d, pnl, op))
    r = pd.DataFrame(res, columns=["d", "pts", "open"]).set_index("d"); return r


def sh(r, a, b):
    x = r[(r.index.year >= a) & (r.index.year <= b)]; p = x.pts / x.open
    return p.mean() / p.std() * np.sqrt(252), p.mean() / p.std() * np.sqrt(len(p)), x.pts.sum() * nb.PT / 1000


if __name__ == "__main__":
    D = nb.days(); ctx = ind.Ctx(D)
    print("Noise Band + level targets      | 2011-19 Sharpe  t    $k/NQ | 2020-26 Sharpe  t    $k/NQ")
    for name, md in (("base (no targets)", None), ("first level", 0.0), ("level >= 0.5 dev", 0.5),
                     ("level >= 1 dev", 1.0), ("level >= 2 dev", 2.0)):
        r = run(D, ctx, md); a = sh(r, 2011, 2019); b = sh(r, 2020, 2026)
        print(f"  {name:28} | {a[0]:6.2f} {a[1]:5.2f} {a[2]:7.0f} | {b[0]:6.2f} {b[1]:5.2f} {b[2]:7.0f}", flush=True)
