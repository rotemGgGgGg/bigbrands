"""LOOP round 5 - refine the user's trade with everything we tested before (FVG, OTE, MSS, EMA, AVP, bias, volatility).

BASE (fixed - the user's rule, reproduces the 2026-10-21 trade at +1.32R): first same-weekday CLUSTER level (>= 2 candles'
wick edges within 10 pt) touched in the window; stop 2 ticks beyond the far edge of the cluster's wick zones; target the
next single opposite wick >= 1R away; flat 15:45; cost 1 pt; one trade a day.
ENTRY (how to get in after the touch):
  touch - limit at the level                          react - the touch candle (5m) closes back out; enter at the close
  mss   - within 30 min a 5m close beyond the touch candle's other extreme; enter at that close
  fvg   - within 30 min a 5m fair value gap in the trade direction forms; limit at its near edge (until 15:00)
  ote   - leg = touch extreme -> the extreme of the next 30 min; limit at 70.5% back into the leg (until 15:00)
FILTER (known at entry):
  none | ema (entry on the trade side of the 5m EMA20) | with (long above / short below yesterday's close)
  | avp (an AVP zone within 10 pt of the level) | calm / wild (yesterday's range below / above the 20-day median)
WINDOW: lon 01:00-04:00 | ny 09:30-11:30 | all 01:00-15:00.          5 x 6 x 3 = 90 combinations.
CONTROL: the same with a random other weekday's candles (fair age). NULL COUNT: combos with t >= 2 in both periods.
Choose 2012-19 (>= 80 trades), judge 2020-26 once. ALIVE = 2020-26 t >= 2.5 and above the control.

    python dfr\\tb_refine.py
"""
import itertools, numpy as np
import ote_core as K
import tb_pda as TB
import tb_trader as T
import tb_cluster as CL

TICK, COST, MIN_STOP, EOD, LAST = 0.25, 1.0, 8.0, 1305, 1260
ENTRIES, FILTERS, WINS = ("touch", "react", "mss", "fvg", "ote"), ("none", "ema", "with", "avp", "calm", "wild"), ("lon", "ny", "all")
K_, TOL = 2, 10.0


def five(s):
    return s["o"][0::5].astype(float), s["h"].reshape(276, 5).max(1).astype(float), s["l"].reshape(276, 5).min(1).astype(float), s["c"][4::5].astype(float)


def ema20(C):
    a, m, out = 2 / 21, C[0], np.empty_like(C)
    for i, v in enumerate(C): m += a * (v - m); out[i] = m
    return out


def first_touch(s, LV, SV, win):
    """-> (bar, d, level, far) of the first cluster level touched in the window, or None."""
    O, H, L, C = five(s); w0, w1 = CL.WIN[win]; p0 = C[w0 - 1]
    longs = [x for x in LV if x[0] < p0]; shorts = [x for x in SV if x[0] > p0]
    for b in range(w0, w1):
        cand = [(1, lv, far) for lv, far, n in longs if L[b] <= lv] + [(-1, lv, far) for lv, far, n in shorts if H[b] >= lv]
        if cand:
            d, lv, far = min(cand, key=lambda x: abs(x[1] - C[b - 1]))
            return b, d, lv, far
    return None


def limit_fill(s, m0, d, e):
    """first minute >= m0 (until 15:00) that trades 2 ticks through the limit e."""
    h, l = s["h"][m0:LAST], s["l"][m0:LAST]
    k = np.flatnonzero(l <= e - 2 * TICK) if d == 1 else np.flatnonzero(h >= e + 2 * TICK)
    return m0 + int(k[0]) if len(k) else None


def entry(s, ev, how):
    """-> (fill minute, entry price) or None."""
    O, H, L, C = five(s); b, d, lv, far = ev
    if how == "touch":
        m = limit_fill(s, 5 * b, d, lv); return (m, lv) if m is not None else None
    if how == "react":
        return (5 * (b + 1), C[b]) if (C[b] > lv if d == 1 else C[b] < lv) else None
    if how == "mss":
        oth = H[b] if d == 1 else L[b]
        q = next((q for q in range(b + 1, min(b + 7, 276)) if (C[q] > oth if d == 1 else C[q] < oth)), None)
        return (5 * (q + 1), C[q]) if q is not None else None
    if how == "fvg":
        q = next((q for q in range(b + 1, min(b + 7, 276)) if (L[q] > H[q - 2] if d == 1 else H[q] < L[q - 2])), None)
        if q is None: return None
        e = L[q] if d == 1 else H[q]; m = limit_fill(s, 5 * (q + 1), d, e)
        return (m, e) if m is not None else None
    if how == "ote":
        ext = L[b] if d == 1 else H[b]; top = H[b:b + 7].max() if d == 1 else L[b:b + 7].min()
        if d * (top - ext) < 8: return None
        e = top - d * 0.705 * abs(top - ext); m = limit_fill(s, 5 * min(b + 7, 275), d, e)
        return (m, e) if m is not None else None


def passes(s, ev, f, e, flt, ctx):
    b, d, lv, far = ev
    if flt == "none": return True
    if flt == "ema": return d * (e - ctx["ema"][min(f // 5, 275) - 1]) > 0
    if flt == "with": return d * (e - float(s["C"])) > 0
    if flt == "avp": return any(a - TOL <= lv <= bb + TOL for _, a, bb in TB.avp_zones(s))
    if flt in ("calm", "wild"):
        if ctx["med"] is None: return False
        return (ctx["rng"] < ctx["med"]) if flt == "calm" else (ctx["rng"] >= ctx["med"])


def trade(s, Z, ev, how, flt, ctx):
    en = entry(s, ev, how)
    if en is None: return None
    f, e = en; b, d, lv, far = ev
    if f >= EOD or not passes(s, ev, f, e, flt, ctx): return None
    st = far - d * 2 * TICK
    if d * (e - st) < MIN_STOP: st = e - d * MIN_STOP
    risk = abs(e - st); lo, hi, kd, _ = Z
    opp = sorted(lo[(kd == -1) & (lo - e >= risk)]) if d == 1 else sorted(hi[(kd == 1) & (e - hi >= risk)], reverse=True)
    tp = float(opp[0]) if len(opp) else None
    pts, _ = K.exit_trade(s, f, d, e, st, tp, EOD)
    return (pts - COST) / risk


def factory(S, idx, ZZ):
    LVS = {i: CL.levels(ZZ[i], K_, TOL) for i in idx}
    rngs = {i: float(S[i]["h"].max() - S[i]["l"].min()) for i in range(len(S))}
    CTX = {}
    for i in idx:
        prev = [rngs[k] for k in range(max(0, i - 21), i - 1)]
        CTX[i] = dict(ema=ema20(five(S[i])[3]), rng=rngs[i - 1] if i > 0 else 0.0, med=float(np.median(prev)) if len(prev) >= 10 else None)
    res = {}
    for win in WINS:
        EV = {i: first_touch(S[i], *LVS[i], win) for i in idx}
        for how, flt in itertools.product(ENTRIES, FILTERS):
            rows = [(S[i]["d"].year, r) for i in idx if EV[i] for r in [trade(S[i], ZZ[i], EV[i], how, flt, CTX[i])] if r is not None]
            res[(how, flt, win)] = (T.stat(rows, 2012, 2019), T.stat(rows, 2020, 2026))
    return res


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); TB.prep(S)
    idx = [i for i, s in enumerate(S) if s["d"].year >= 2012]; rng = np.random.default_rng(41)
    print(f"{len(idx)} sessions. Zones (real weekday + random other weekday, fair age) ...", flush=True)
    ZR = {i: T.day_zones(S, i, S[i]["d"].weekday()) for i in idx}
    ZC = {i: T.day_zones(S, i, int(rng.choice([w for w in range(5) if w != S[i]["d"].weekday()])), min_age=5) for i in idx}
    R, C = factory(S, idx, ZR), factory(S, idx, ZC)
    print("\n entry  filter win |  2012-19: n  win%   avgR    t  |  2020-26: n  win%   avgR    t  | other weekday 20-26")
    sc = lambda X, q: X[q][0][3] if X[q][0][0] >= 80 and not np.isnan(X[q][0][3]) else -99
    top = sorted(R, key=lambda q: -sc(R, q))[:30]
    for q in top:
        a, b = R[q]; c = C[q][1]
        print(f" {q[0]:6} {q[1]:6} {q[2]:3} | {a[0]:6d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:6d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} | {c[2]:+.3f} t {c[3]:5.2f}")
    both = lambda X: sum(1 for v in X.values() if np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
    print(f"\ncombos with t >= 2 in BOTH periods: REAL {both(R)} vs OTHER WEEKDAY {both(C)}")
    q = top[0]; a, b = R[q]; c = C[q][1]
    alive = b[3] >= 2.5 and b[2] > np.nan_to_num(c[2], nan=-9)
    print(f"CHOSEN on 2012-19: {q} (t {a[3]:.2f})\nJUDGED on 2020-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | other weekday {c[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - refined time-based clusters are a candidate" if alive else "NO EDGE in round 5"))
