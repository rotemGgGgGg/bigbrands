"""PSP factory: PSP (NQ vs ES opposite colours) combined with every location / confirmation / window / target at once.

Location of the setup (reversal trades):
  avp    - touch of an AVP zone (blue = prev close +/-0.15%, ladders VWAP +/- k*S), direction from where price came
  swing  - the 5-min candle makes a new 1-hour high (-> short) or low (-> long)
  pdhl   - the candle trades beyond the previous session's high (-> short) or low (-> long)
  asia   - after 00:00, beyond the Asia range 18:00-00:00 high (-> short) or low (-> long)
  any    - every candle; direction = against the last 30 minutes' move
PSP    : '1' (the signal candle is a PSP) | '2' (it and the next one) | 'none' (control: same setups without PSP)
Confirm: 'none' (enter at the close of the last signal candle) | 'mss' (within 30 min a close beyond the signal candles'
         other extreme - enter there) | 'ema' (the entry close is on the trade side of the 5-min EMA20)
Window : 'am' 09:30-12:00 | 'rth' 09:30-15:15 | 'all' 00:00-15:15 (signal candle)
Stop 2 ticks beyond the signal extreme (never < 8 pt); target 2R / 3R / 15:45. Engine ote_core.exit_trade (stop checked in
the fill minute, stop before target, flat 15:45), cost 1 pt, one position at a time, t on daily sums.
Choose on 2020-23, judge 2024-25 once. 5 x 3 x 3 x 3 x 3 = 405 combinations.
NULL RUN: the whole factory again with ES taken from a RANDOM other day (fake PSP at the same frequency). The best
combination of the real factory must beat the best of the null factory, or the 'winner' is what luck alone produces.
ALIVE = chosen combo: 2024-25 daily t >= 3.0, above its 'none' twin and above its null twin.

    python dfr\\psp_factory.py        (needs databento/ES.npz: python multi\\histdata_npz.py SPXUSD ES)
"""
import os, itertools, numpy as np, pandas as pd
import ote_core as K
import tb_pda as TB
import psp as PS

TICK, COST, MIN_STOP, EOD = 0.25, 1.0, 8.0, 1305
LOCS, PSPS, CONFS, WINS, TGTS = ("avp", "swing", "pdhl", "asia", "any"), ("1", "2", "none"), ("none", "mss", "ema"), ("am", "rth", "all"), ("2R", "3R", "15:45")
WIN = {"am": (186, 216), "rth": (186, 255), "all": (72, 255)}


def ema_prev(c, n=20, seed=None):
    a = 2.0 / (n + 1); out = np.empty_like(c); m = c[0] if seed is None else seed
    for i, v in enumerate(c):
        m = m + a * (v - m); out[i] = m
    return out


def setups(s, prev, loc):
    """-> array d per 5-min bar (+1 long, -1 short, 0 none) for a location."""
    O, H, L, C = PS.five(s); d = np.zeros(276, int)
    if loc == "avp":
        for j in range(1, 276):
            for n, a, b in PS.zones_of(s):
                if H[j] < a or L[j] > b: continue
                ref = O[j] if not (a <= O[j] <= b) else C[j - 1]
                d[j] = 1 if ref > b else -1 if ref < a else 0
                break
    elif loc == "swing":
        for j in range(12, 276):
            up, dn = H[j] > H[j - 12:j].max(), L[j] < L[j - 12:j].min()
            d[j] = -1 if up and not dn else 1 if dn and not up else 0       # both = outside candle, no direction
    elif loc == "pdhl" and prev is not None:
        ph, pl = float(prev["h"].max()), float(prev["l"].min())
        d[(H > ph) & (L >= pl)] = -1; d[(L < pl) & (H <= ph)] = 1
    elif loc == "asia":
        ah, al = H[:72].max(), L[:72].min()
        k = np.arange(276) >= 72
        d[k & (H > ah) & (L >= al)] = -1; d[k & (L < al) & (H <= ah)] = 1
    elif loc == "any":
        mv = np.r_[np.zeros(6), C[6:] - C[:-6]]
        d = -np.sign(mv).astype(int)
    return d


def trades(s, e20, D, P, psp, conf, win, tgt):
    """-> list of R for one day."""
    O, H, L, C = PS.five(s); w0, w1 = WIN[win]; out, free = [], -1
    ok = D != 0
    if psp == "1": ok &= P
    if psp == "2": ok &= P & np.r_[P[1:], False]
    ok[:max(w0, 1)] = False; ok[w1:] = False
    for j in np.flatnonzero(ok):
        d = D[j]
        if 5 * j <= free: continue
        last = j + 1 if psp == "2" else j
        ext = L[j:last + 1].min() if d == 1 else H[j:last + 1].max()
        oth = H[j:last + 1].max() if d == 1 else L[j:last + 1].min()
        k = last
        if conf == "mss":
            k = next((q for q in range(last + 1, min(last + 7, 276)) if (C[q] > oth if d == 1 else C[q] < oth)), None)
            if k is None: continue
            ext = L[j:k + 1].min() if d == 1 else H[j:k + 1].max()
        if conf == "ema" and not ((C[k] > e20[k]) if d == 1 else (C[k] < e20[k])): continue
        f = 5 * (k + 1)
        if f >= EOD: continue
        e = C[k]; st = ext - d * 2 * TICK
        if d * (e - st) < MIN_STOP: st = e - d * MIN_STOP
        risk = abs(e - st)
        tp = None if tgt == "15:45" else e + d * float(tgt[:-1]) * risk
        pts, xm = K.exit_trade(s, f, d, e, st, tp, EOD)
        out.append((pts - COST) / risk); free = xm
    return out


def stat(rows, a, b):
    x = [(d, r) for d, r in rows if a <= d.year <= b]
    if len(x) < 30: return len(x), np.nan, np.nan, np.nan
    r = np.array([v for _, v in x]); df = pd.Series(r).groupby([d for d, _ in x]).sum()
    return len(r), 100 * float((r > 0).mean()), float(r.mean()), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df)))


def factory(days, prevs, E20, Pm, quiet=False):
    """-> {combo: (choose stats, judge stats)}"""
    res = {}
    for loc in LOCS:
        DD = [setups(s, p, loc) for s, p in zip(days, prevs)]
        for psp, conf, win, tgt in itertools.product(PSPS, CONFS, WINS, TGTS):
            rows = []
            for s, e20, D, P in zip(days, E20, DD, Pm):
                rows += [(s["d"], r) for r in trades(s, e20, D, P, psp, conf, win, tgt)]
            res[(loc, psp, conf, win, tgt)] = (stat(rows, 2020, 2023), stat(rows, 2024, 2026))
    return res


if __name__ == "__main__":
    import dfr_zones as DZ
    if not os.path.exists(DZ.DATA + "databento/ES.npz"):
        raise SystemExit("ES data missing: python multi\\histdata_npz.py SPXUSD ES")
    S = DZ.load(); TB.prep(S, {})
    DZ.SYMBOL = "ES"; E = {str(x["d"].date()): x for x in DZ.load()}
    idx = [k for k, s in enumerate(S) if str(s["d"].date()) in E and k > 0]
    days, prevs = [S[k] for k in idx], [S[k - 1] for k in idx]
    c_all = np.concatenate([PS.five(s)[3] for s in days]); e_all = ema_prev(c_all)
    E20 = [e_all[276 * q:276 * (q + 1)] for q in range(len(days))]
    Preal = [PS.psp_mask(PS.five(s), PS.five(E[str(s["d"].date())])) for s in days]
    rng = np.random.default_rng(3); keys = list(E)
    Pnull = [PS.psp_mask(PS.five(s), PS.five(E[keys[rng.integers(len(keys))]])) for s in days]
    print(f"{len(days)} days. Real factory ...", flush=True)
    R = factory(days, prevs, E20, Preal)
    print("Null factory (ES from random days) ...", flush=True)
    N = factory(days, prevs, E20, Pnull)
    print("\n loc   psp  conf win tgt   |   2020-23: n   win%   avgR    t  |   2024-25: n   win%   avgR    t  | none 24-25 | null 24-25")
    score = lambda X, k: np.nan_to_num(X[k][0][3], nan=-99) if X[k][0][0] >= 100 else -99    # >= 100 trades to be chosen
    top = sorted(R, key=lambda k: -score(R, k))[:25]
    for k in top:
        a, b = R[k]; nn = R[(k[0], "none") + k[2:]][1]; nu = N[k][1]
        print(f" {k[0]:5} {k[1]:4} {k[2]:4} {k[3]:3} {k[4]:5} | {a[0]:6d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:6d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} |"
              f" {nn[2]:+.3f}     | {nu[2]:+.3f}")
    bestR = max(score(R, k) for k in R if k[1] != "none")
    bestN = max(score(N, k) for k in N if k[1] != "none")
    pos = lambda X: sum(1 for k, v in X.items() if k[1] != "none" and np.nan_to_num(v[0][3], nan=-9) >= 2 and np.nan_to_num(v[1][3], nan=-9) >= 2)
    print(f"\nbest 2020-23 t among PSP combos: REAL {bestR:.2f} vs NULL {bestN:.2f}")
    print(f"PSP combos with t >= 2 in BOTH periods: REAL {pos(R)} vs NULL {pos(N)}")
    k = top[0] if top[0][1] != "none" else next(t for t in top if t[1] != "none")
    a, b = R[k]; nn = R[(k[0], "none") + k[2:]][1]; nu = N[k][1]
    alive = b[3] >= 3.0 and b[2] > nn[2] and b[2] > nu[2]
    print(f"CHOSEN on 2020-23: {k} (t {a[3]:.2f})")
    print(f"JUDGED on 2024-25: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | without PSP {nn[2]:+.3f}R | null PSP {nu[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - next: real ES data and paper trading" if alive else "NO EDGE in this factory"))
