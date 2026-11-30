"""LOOP round 3 - the user's EYE: all 200 weeks of zones stay on the chart, the trader picks the STRONG ones.

From the 2026-10-21 trade (code trace, round 2): the entry was where TWO same-weekday wicks end at the same price
(Jun 10 high 29,854.00 + Jul 8 high 29,848.75), the stop BELOW the whole candle zone (29,693.25, not the reaction low),
the target the next STRONG level (30,077.25), skipping a single wick on the way (29,914.50).
So, mechanically:
  LEVEL  = a cluster: the near edges (long: upper-wick highs below price; short: lower-wick lows above) of >= `k`
           DIFFERENT same-weekday candles within `tol` pt. Its price = the mean of those edges.
  ENTRY  'touch' = limit at the level (filled if price trades 2 ticks through) | 'react' = a 5-min candle tags it
           (comes from the other side, extreme within `tol` of it) and closes back out; entry at that close.
  STOP   'zone' = 2 ticks beyond the FAR edge of the cluster's wick zones (the user) | 'react' = beyond the reaction
           extreme. Never < 8 pt.
  TARGET 'wick' (round 4, the user: 'the target was a time-based level for shorts') = the next single opposite wick
         (long: lower-wick low above) at least 1R away - with the wide zone stop that is 30,078 on 2026-10-21, R:R 1.37
         exactly like the user's trade | 'next' = the next opposite cluster (long: lower-wick cluster above) at least 1R away (the user) | 2R | 15:45.
  One trade a day: the first level touched in the window. Windows: 'lon' 01:00-04:00 (the user's 01:30), 'ny'
  09:30-11:30, 'all' 01:00-15:00. k 2/3, tol 5/10/20.
  2 x 3 x 2 x 2 x 3 x 3 = 216 combinations.
CONTROL: random other weekday, candles >= 5 days old (fair age). Choose 2012-19 (>= 100 trades), judge 2020-26 once.
ALIVE = 2020-26 t >= 2.5 and above the control.

    python dfr\\tb_cluster.py
    python dfr\\tb_cluster.py --day 2026-10-21      (the levels and the trade of one day)
"""
import itertools, sys, numpy as np, pandas as pd
import ote_core as K
import tb_pda as TB
import tb_trader as T

TICK, COST, MIN_STOP, EOD = 0.25, 1.0, 8.0, 1305
KS, TOLS, ENTRIES, STOPS, TGTS, WINS = (2, 3), (5.0, 10.0, 20.0), ("touch", "react"), ("zone", "react"), ("wick", "next", "2R", "15:45"), ("lon", "ny", "all")
WIN = {"lon": (84, 120), "ny": (186, 210), "all": (84, 252)}


def clusters(edges, fars, src, k, tol):
    """edges sorted -> [(level, far edge, n candles)]: groups of near edges of >= k different candles within tol."""
    o = np.argsort(edges); e, f, s = edges[o], fars[o], src[o]; out, i = [], 0
    while i < len(e):
        j = i
        while j + 1 < len(e) and e[j + 1] - e[i] <= tol: j += 1
        if len(set(s[i:j + 1].tolist())) >= k:
            out.append((float(e[i:j + 1].mean()), f[i:j + 1], len(set(s[i:j + 1].tolist()))))
            i = j + 1
        else: i += 1
    return out


def levels(Z, k, tol):
    """-> (long levels [(lvl, far, n)], short levels) from the day's zones. Long: upper wicks (near = high, far = low
    of the wick zone); short: lower wicks (near = low, far = high)."""
    lo, hi, kd, src = Z
    if not len(lo): return [], []
    u, d = kd == 1, kd == -1
    L = [(l, float(f.min()), n) for l, f, n in clusters(hi[u], lo[u], src[u], k, tol)]
    S = [(l, float(f.max()), n) for l, f, n in clusters(lo[d], hi[d], src[d], k, tol)]
    return L, S


def trade_day(s, LV, SV, entry, stop, tgt, win, tol, Z=None):
    """first level touched in the window -> R after cost, or None."""
    w0, w1 = WIN[win]; h, l, c = s["h"], s["l"], s["c"]
    p0 = float(c[5 * w0 - 1])
    longs = [x for x in LV if x[0] < p0]; shorts = [x for x in SV if x[0] > p0]
    if not longs and not shorts: return None
    H5 = h.reshape(276, 5).max(1); L5 = l.reshape(276, 5).min(1); C5 = c[4::5]
    for b in range(w0, w1):
        cand = []
        for lv, far, n in longs:
            if L5[b] <= lv - (2 * TICK if entry == "touch" else 0): cand.append((1, lv, far))
        for lv, far, n in shorts:
            if H5[b] >= lv + (2 * TICK if entry == "touch" else 0): cand.append((-1, lv, far))
        if not cand: continue
        d, lv, far = min(cand, key=lambda x: abs(x[1] - float(C5[b - 1])))         # the level met first
        if entry == "touch":
            m0 = 5 * b; mm = np.flatnonzero(l[m0:m0 + 5] <= lv - 2 * TICK) if d == 1 else np.flatnonzero(h[m0:m0 + 5] >= lv + 2 * TICK)
            f, e, ext = m0 + int(mm[0]), lv, None
        else:
            if d == 1 and not (L5[b] >= lv - tol and C5[b] > lv): return None      # no reaction at the first level met
            if d == -1 and not (H5[b] <= lv + tol and C5[b] < lv): return None
            f, e, ext = 5 * (b + 1), float(C5[b]), (L5[b] if d == 1 else H5[b])
        if f >= EOD: return None
        base = far if stop == "zone" or ext is None else ext
        st = base - d * 2 * TICK
        if d * (e - st) < MIN_STOP: st = e - d * MIN_STOP
        risk = abs(e - st)
        if tgt == "wick":                                                        # round 4: the user's target
            lo, hi, kd, _ = Z
            opp = sorted(lo[(kd == -1) & (lo - e >= risk)]) if d == 1 else sorted(hi[(kd == 1) & (e - hi >= risk)], reverse=True)
            tp = float(opp[0]) if len(opp) else None
        elif tgt == "next":
            opp = sorted(x[0] for x in SV if x[0] - e >= risk) if d == 1 else sorted((x[0] for x in LV if e - x[0] >= risk), reverse=True)
            tp = opp[0] if opp else None
        elif tgt == "15:45": tp = None
        else: tp = e + d * 2 * risk
        pts, _ = K.exit_trade(s, f, d, e, st, tp, EOD)
        return (pts - COST) / risk
    return None


def run(S, idx, ZZ):
    res = {}
    for k, tol in itertools.product(KS, TOLS):
        LVS = {i: levels(ZZ[i], k, tol) for i in idx}
        for entry, stop, tgt, win in itertools.product(ENTRIES, STOPS, TGTS, WINS):
            if entry == "touch" and stop == "react": continue
            rows = [(S[i]["d"].year, r) for i in idx for r in [trade_day(S[i], *LVS[i], entry, stop, tgt, win, tol, ZZ[i])] if r is not None]
            res[(k, tol, entry, stop, tgt, win)] = (T.stat(rows, 2012, 2019), T.stat(rows, 2020, 2026))
    return res


def day_trace(S, date):
    i = next((q for q, s in enumerate(S) if str(s["d"].date()) == date), None)
    if i is None: raise SystemExit(f"{date}: no session")
    s = S[i]; Z = T.day_zones(S, i, s["d"].weekday())
    for k, tol in ((2, 10.0), (3, 10.0)):
        L, Sh = levels(Z, k, tol); p = float(s["o"][0])
        print(f"{date} k={k} tol={tol}: long levels below / short levels above the open {p:.2f} (nearest 6):")
        print("   long : " + "  ".join(f"{l:.2f}(n{n}, stop {f:.2f})" for l, f, n in sorted([x for x in L if x[0] < p], key=lambda x: -x[0])[:6]))
        print("   short: " + "  ".join(f"{l:.2f}(n{n}, stop {f:.2f})" for l, f, n in sorted([x for x in Sh if x[0] > p], key=lambda x: x[0])[:6]))
        for tgt in ("next", "wick"):
            r = trade_day(s, L, Sh, "touch", "zone", tgt, "lon", tol, Z)
            print(f"   trade touch/zone/{tgt}/lon: {'none' if r is None else f'{r:+.2f}R'}")


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); TB.prep(S)
    if "--day" in sys.argv: day_trace(S, sys.argv[sys.argv.index("--day") + 1]); raise SystemExit
    idx = [i for i, s in enumerate(S) if s["d"].year >= 2012]; rng = np.random.default_rng(31)
    print(f"{len(idx)} sessions. Zones (real weekday + random other weekday, fair age) ...", flush=True)
    ZR = {i: T.day_zones(S, i, S[i]["d"].weekday()) for i in idx}
    ZC = {i: T.day_zones(S, i, int(rng.choice([w for w in range(5) if w != S[i]["d"].weekday()])), min_age=5) for i in idx}
    R, C = run(S, idx, ZR), run(S, idx, ZC)
    print("\n k  tol  entry stop  tgt   win |  2012-19: n  win%   avgR    t  |  2020-26: n  win%   avgR    t  | other weekday 20-26")
    sc = lambda X, q: X[q][0][3] if X[q][0][0] >= 100 and not np.isnan(X[q][0][3]) else -99
    top = sorted(R, key=lambda q: -sc(R, q))[:25]
    for q in top:
        a, b = R[q]; c = C[q][1]
        print(f" {q[0]} {q[1]:4.0f}  {q[2]:5} {q[3]:5} {q[4]:5} {q[5]:3} | {a[0]:6d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:6d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} | {c[2]:+.3f} t {c[3]:5.2f}")
    both = lambda X: sum(1 for v in X.values() if np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
    print(f"\ncombos with t >= 2 in BOTH periods: REAL {both(R)} vs OTHER WEEKDAY {both(C)}")
    q = top[0]; a, b = R[q]; c = C[q][1]
    alive = b[3] >= 2.5 and b[2] > np.nan_to_num(c[2], nan=-9)
    print(f"CHOSEN on 2012-19: {q} (t {a[3]:.2f})\nJUDGED on 2020-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | other weekday {c[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - the user's eye (clusters) is a candidate" if alive else "NO EDGE in round 3"))
