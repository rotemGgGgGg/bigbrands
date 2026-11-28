"""Is the OTE result real? Stress tests of the OTE trade (no zone filter), rules otherwise identical to ote_zones.py.

  fill  : touch (as in ote_zones) / price must trade 1 tick or 2 ticks THROUGH the 0.705 limit (realistic queue)
  cost  : 0 pt (gross edge) / 1 pt
  per day : every touch / only the first OTE trade of the day (removes correlated trades)
Reported for ote_B (target the leg extreme) and ote_ext (target +0.27), 2011-19 vs 2020-26, plus year by year.

    python dfr/ote_check.py      (~10 minutes)
"""
import numpy as np
from dfr_zones import load
import ote_zones as OZ

TICK = 0.25


def ote_trades(s, fill_ticks, cost, first_only):
    h, l, c = s["h"], s["l"], s["c"]; th = OZ.TH * s["C"]; out = []
    state, piv = 0, None; hi, lo = h[OZ.T0], l[OZ.T0]; legs = {1: None, -1: None}
    for j in range(OZ.T0, OZ.T1):
        for d in (1, -1):
            g = legs[d]
            if g is None or g[2]: continue
            A, B = g[0], g[1]; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A): g[2] = True; continue
            e = B - d * 0.705 * size; need = e - d * fill_ticks * TICK
            if (d == 1 and l[j] <= need) or (d == -1 and h[j] >= need):
                g[2] = True; R = abs(e - (A - d * 0.5))
                for tp, k in ((B, 0), (B + d * 0.27 * size, 1)):
                    st = A - d * 0.5; r = None
                    for m in range(j + 1, OZ.T1):
                        if (d == 1 and l[m] <= st) or (d == -1 and h[m] >= st): r = -1.0; break
                        if (d == 1 and h[m] >= tp) or (d == -1 and l[m] <= tp): r = (tp - e) * d / R; break
                    if r is None: r = (c[OZ.T1 - 1] - e) * d / R
                    out.append((k, r - cost / R))
                if first_only: return out
        if state == 1:
            if h[j] > hi: hi = h[j]; legs[1] = [piv, hi, False]
            if l[j] <= hi - th: state, piv, lo = -1, hi, l[j]; legs[-1] = [hi, lo, False]
        elif state == -1:
            if l[j] < lo: lo = l[j]; legs[-1] = [piv, lo, False]
            if h[j] >= lo + th: state, piv, hi = 1, lo, h[j]; legs[1] = [lo, hi, False]
        else:
            hi, lo = max(hi, h[j]), min(lo, l[j])
            if h[j] >= lo + th: state, piv, hi = 1, lo, h[j]; legs[1] = [lo, hi, False]
            elif l[j] <= hi - th: state, piv, lo = -1, hi, l[j]; legs[-1] = [hi, lo, False]
        for d in (1, -1):
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    return out


def st(x):
    x = np.asarray(x)
    return (len(x), x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 2 else (len(x), np.nan, np.nan)


if __name__ == "__main__":
    S = load(); print(f"{len(S)} sessions", flush=True)
    print("\n fill        cost  per day | target  | 2011-19: n   avgR     t  | 2020-26: n   avgR     t")
    keep = None
    for fill in (0, 1, 2):
        for cost in (0.0, 1.0):
            for first in (False, True):
                T = [(s["d"].year, k, r) for s in S for k, r in ote_trades(s, fill, cost, first)]
                for k, name in ((0, "B"), (1, "ext")):
                    a = st([r for y, kk, r in T if y <= 2019 and kk == k]); b = st([r for y, kk, r in T if y >= 2020 and kk == k])
                    print(f" {['touch', '1 tick', '2 ticks'][fill]:8}  {cost:4.0f}  {'first' if first else 'all  '}   | {name:6}  | {a[0]:6d} {a[1]:+.3f} {a[2]:6.2f} | {b[0]:6d} {b[1]:+.3f} {b[2]:6.2f}", flush=True)
                if fill == 2 and cost == 1.0 and first: keep = T
    print("\nYEAR BY YEAR - strictest version (2 ticks through, 1 pt cost, first trade of the day), target ext, avg R:")
    print("  " + "  ".join(f"{y}:{np.mean([r for yy, k, r in keep if yy == y and k == 1]):+.2f}" for y in sorted({y for y, _, _ in keep})))
