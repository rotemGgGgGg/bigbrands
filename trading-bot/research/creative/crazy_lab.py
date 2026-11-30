"""CREATIVE LAB - 12 time-based theories nobody handed us, written BEFORE the run, one big run (real + nulls).

Every theory is a one-trade-a-day rule on NQ 1-minute (Databento, 18:00-17:00 NY sessions, back-adjusted across rolls).
Values in basis points of price; cost 1 NQ point per trade (converted to bps of that day's price).
Each theory has a NULL that keeps everything except the one thing the theory claims matters (the clock, the weekday,
the analog days, the calendar...). The theory's claim is only alive if the real version beats its null.

  PTMAP     price-time memory map: price enters a spot where it has traded AT THIS CLOCK TIME much more than at other
            times (last 20/60 days) -> bounce or break.          NULL: the map built from the wrong clock (+11.5 h).
  CLOCKWICK time + price: a same-weekday daily high/low (52 weeks) touched within 15/60 min of the CLOCK TIME it was
            printed.                                              NULL: the print times taken from random days.
  SWEEP     same-weekday wick CLUSTER (2 candles, 10 pt) swept through and reclaimed within 15 min -> trade the return.
                                                                  NULL: clusters of another weekday (fair age).
  SPEED     arrival speed: the first break of yesterday's / the overnight high-low in 09:30-15:00, split fast (>= 0.25
            ATR in the last 30 min) / slow (< 0.10 ATR).          NULL: the levels moved 0.2-0.8 ATR.
  ECHO      analog days: today's 18:00-09:30 path shape vs every past day (correlation); the K most similar days
            vote on 09:30 -> +60 min / 15:45.                     NULL: K random past days vote.
  GHOST     at 10:00 / 12:00 / 14:00 trade toward where price was at the same clock time yesterday / last week.
                                                                  NULL: the 'ghost' from a random day 2-30 sessions back.
  MIRROR    the move into 03:00 / 09:30 over k minutes predicts the move out of it over the same k (continue or mirror).
                                                                  NULL: a random pivot minute 10:00-13:10 instead.
  FIBTIME   at 09:30 + 21/34/55/89/144 min (Fibonacci minutes) fade the move since the open / last 15 min.
                                                                  NULL: the same offsets moved +-4-6 min.
  XCLOCK    at the clock time yesterday / last week printed its HIGH (or LOW), fade the last 60 minutes.
                                                                  NULL: a random clock time.
  RVOL      first 5-min bar 09:35-12:30 whose volume is 2-3x the average of THE SAME 5 MINUTES on the last 20 days
            -> follow it.                                         NULL: the average of the slot one hour later.
  CALENDAR  forced flows: turn of month, first / last trading day, options-expiry Friday, the Monday after it, quarter
            end, mid-month -> 09:30 to 15:45.                     NULL: the calendar shifted 3-8 sessions.
  DEJAVU    at 09:30 price is (within 10/30 bp) where it was at 09:30 on past days whose night went the same way ->
            follow what those days did next.                      NULL: random past days instead of the matches.

PROTOCOL (per theory): the direction (follow / fade) and the best setting are CHOSEN on 2012-19 (>= 100 trades),
JUDGED once on 2020-26. NNULL null runs repeat the choice inside each null. ALIVE = 2012-19 net t >= 2, 2020-26 net
t >= 2, and the real 2020-26 t above every null's chosen 2020-26 t.
Writes creative/crazy_results.json (the Creative Lab page in Edge Lab reads it).

    python creative\\crazy_lab.py                 (all 12, 20 nulls each - ~10-40 minutes)
    python creative\\crazy_lab.py --only ECHO      (one theory)       --nulls 3   (fewer nulls)
    python creative\\crazy_lab.py --round 1        (the 12 above)      --round 2 (default: the survivor family)  --round all
"""
import os, sys, json, time, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr"))
EOD, COST, NMIN = 1305, 1.0, 100
OUT = os.environ.get("CRAZY_OUT") or os.path.join(H, "crazy_results.json")


# ------------------------------------------------------------------------------------------------ data
class Data:
    def __init__(self, S):
        self.S = S
        self.o, self.h, self.l, self.c = (np.stack([np.asarray(s[k], float) for s in S]) for k in "ohlc")
        self.v = np.stack([np.asarray(s.get("v", np.zeros(1380)), float) for s in S])
        self.d = pd.DatetimeIndex([s["d"] for s in S]); self.n = len(S)
        self.G = np.array([float(s.get("G", 0.0)) for s in S]); self.yr = self.d.year.values; self.wd = self.d.weekday.values
        self.px = self.c[:, 0]; self.costb = COST / self.px * 1e4
        self.rng = self.h.max(1) - self.l.min(1)
        r = pd.Series(self.rng).rolling(20).mean().shift(1).values
        self.atr = np.where(np.isfinite(r), r, np.nan)
        self.hm, self.lm = self.h.argmax(1), self.l.argmin(1)

    def lag(self, days):
        """index of the session `days` calendar days back (1 = previous session within 4 days, 7 = same weekday), -1."""
        pos = {x: i for i, x in enumerate(self.d)}; out = np.full(self.n, -1)
        for i, x in enumerate(self.d):
            if days == 1: out[i] = i - 1 if i > 0 and (x - self.d[i - 1]).days <= 4 else -1
            else: out[i] = pos.get(x - pd.Timedelta(days=days), -1)
        return out

    def adj(self, i, k):
        return self.G[i] - self.G[k]

    def move(self, i, j, d, h):
        """raw signed bps of a trade entered at the close of minute j, exit h minutes later (0 = 15:45). nan if late."""
        if j < 1 or j >= EOD - 1 or d == 0 or not np.isfinite(d): return np.nan
        x = EOD if h == 0 else j + h
        if x > EOD: return np.nan
        return d * (self.c[i, x] - self.c[i, j]) / self.px[i] * 1e4


def nanarr(n): return np.full(n, np.nan)


# ------------------------------------------------------------------------------------------------ theories
def t_ptmap(D, rng):
    rot = 0 if rng is None else 690
    keys = [(L, thr, h) for L in (20, 60) for thr in (2.0, 4.0) for h in (30, 120)]; out = {k: nanarr(D.n) for k in keys}
    bars = np.arange(935, 1260, 5)
    for i in range(60, D.n):
        p = D.c[i, bars]; w = 0.0005 * D.px[i]
        for L in (20, 60):
            ks = np.arange(i - L, i); P = D.c[ks] + (D.G[i] - D.G[ks])[:, None]
            allp = np.sort(P.ravel())
            da = (np.searchsorted(allp, p + w) - np.searchsorted(allp, p - w)) / allp.size
            slots = ((bars + rot) % 1380) // 30; dc = np.empty(len(bars))
            for s in np.unique(slots):
                sp = np.sort(P[:, s * 30:s * 30 + 30].ravel()); m = slots == s
                dc[m] = (np.searchsorted(sp, p[m] + w) - np.searchsorted(sp, p[m] - w)) / sp.size
            ratio = np.where(da > 0, dc / np.maximum(da, 1e-12), 0.0)
            for thr in (2.0, 4.0):
                hot = ratio >= thr; ent = np.flatnonzero(hot[1:] & ~hot[:-1]) + 1
                if not len(ent): continue
                j = int(bars[ent[0]]); d = 1 if D.c[i, j - 5] > D.c[i, j] else -1          # + = bounce back
                for h in (30, 120): out[(L, thr, h)][i] = D.move(i, j, d, h)
    return out


def t_clockwick(D, rng):
    hm, lm = (D.hm, D.lm) if rng is None else (D.hm[rng.permutation(D.n)], D.lm[rng.permutation(D.n)])
    hi, lo = D.h.max(1), D.l.min(1)
    keys = [(W, tol, h) for W in (15, 60) for tol in (0.0, 5.0) for h in (30, 120)]; out = {k: nanarr(D.n) for k in keys}
    for i in range(1, D.n):
        ks = [k for k in range(max(0, i - 400), i) if D.wd[k] == D.wd[i] and 7 <= (D.d[i] - D.d[k]).days <= 364]
        if not ks: continue
        lev = [(hi[k] + D.adj(i, k), hm[k]) for k in ks] + [(lo[k] + D.adj(i, k), lm[k]) for k in ks]
        for W in (15, 60):
            for tol in (0.0, 5.0):
                tp = tol * D.px[i] / 1e4; best = None
                for L, t in lev:
                    a, b = max(int(t) - W, 1), min(int(t) + W, EOD - 31)
                    if a >= b: continue
                    hh, ll = D.h[i, a:b], D.l[i, a:b]; ph, pl = D.h[i, a - 1:b - 1], D.l[i, a - 1:b - 1]
                    above, below = pl > L + tp, ph < L - tp
                    t_ = (hh >= L - tp) & (ll <= L + tp) & (above | below)
                    if t_.any():
                        q = int(t_.argmax())
                        if best is None or a + q < best[0]: best = (a + q, 1 if above[q] else -1)
                if best:
                    for h in (30, 120): out[(W, tol, h)][i] = D.move(i, best[0], best[1], h)
    return out


def t_sweep(D, rng):
    import tb_trader as T, tb_cluster as CL
    keys = [(x, h) for x in (0.0003, 0.001) for h in (60, 0)]; out = {k: nanarr(D.n) for k in keys}
    for i in range(1, D.n):
        if D.yr[i] < 2012: continue
        wd = D.wd[i]
        Z = T.day_zones(D.S, i, wd, "52w") if rng is None else T.day_zones(D.S, i, int(rng.choice([w for w in range(5) if w != wd])), "52w", min_age=5)
        LV, SV = CL.levels(Z, 2, 10.0)
        if not LV and not SV: continue
        H5 = D.h[i].reshape(276, 5).max(1); L5 = D.l[i].reshape(276, 5).min(1); C5 = D.c[i, 4::5]; p0 = C5[83]
        longs = [x[0] for x in LV if x[0] < p0]; shorts = [x[0] for x in SV if x[0] > p0]
        for x in (0.0003, 0.001):
            xp = x * D.px[i]; ev = None
            for b in range(84, 249):
                for lv in longs:
                    if L5[b] < lv - xp:
                        q = next((q for q in range(b, b + 3) if C5[q] > lv), None)
                        if q is not None: ev = (5 * q + 4, 1)
                        break
                if ev: break
                for lv in shorts:
                    if H5[b] > lv + xp:
                        q = next((q for q in range(b, b + 3) if C5[q] < lv), None)
                        if q is not None: ev = (5 * q + 4, -1)
                        break
                if ev: break
            if ev:
                for h in (60, 0): out[(x, h)][i] = D.move(i, ev[0], ev[1], h)
    return out


def t_speed(D, rng):
    keys = [(lv, sp, h) for lv in ("pd", "on") for sp in ("fast", "slow") for h in (30, 120)]; out = {k: nanarr(D.n) for k in keys}
    for i in range(21, D.n):
        a = D.atr[i]
        if not np.isfinite(a) or a <= 0: continue
        for lv in ("pd", "on"):
            if lv == "pd": up, dn = D.h[i - 1].max() + D.adj(i, i - 1), D.l[i - 1].min() + D.adj(i, i - 1)
            else: up, dn = D.h[i, :930].max(), D.l[i, :930].min()
            if rng is not None: up += rng.uniform(0.2, 0.8) * a * rng.choice([-1, 1]); dn += rng.uniform(0.2, 0.8) * a * rng.choice([-1, 1])
            hh, ll = D.h[i, 930:1260], D.l[i, 930:1260]; ph, pl = D.h[i, 929:1259], D.l[i, 929:1259]
            bu = np.flatnonzero((hh > up) & (ph <= up)); bd = np.flatnonzero((ll < dn) & (pl >= dn))
            cand = [(int(bu[0]), 1)] if len(bu) else []
            if len(bd): cand.append((int(bd[0]), -1))
            if not cand: continue
            q, d = min(cand); j = 930 + q
            spd = abs(D.c[i, j] - D.c[i, j - 30]) / a
            for sp in ("fast", "slow"):
                if (sp == "fast" and spd >= 0.25) or (sp == "slow" and spd < 0.10):
                    for h in (30, 120): out[(lv, sp, h)][i] = D.move(i, j, d, h)          # + = follow the break
    return out


def t_echo(D, rng):
    keys = [(K, pool, h) for K in (10, 40) for pool in (250, 1000) for h in (60, 0)]; out = {k: nanarr(D.n) for k in keys}
    R = np.diff(D.c[:, 14:930:15], axis=1); R = R - R.mean(1, keepdims=True)
    Z = R / np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-9)
    fwd = {h: ((D.c[:, EOD if h == 0 else 929 + h] - D.c[:, 929]) / np.where(np.isfinite(D.atr) & (D.atr > 0), D.atr, np.nan)) for h in (60, 0)}
    for i in range(300, D.n):
        for pool in (250, 1000):
            ks = np.arange(max(21, i - pool), i - 60)
            if len(ks) < 100: continue
            if rng is None: order = ks[np.argsort(-(Z[ks] @ Z[i]))]
            else: order = rng.permutation(ks)
            for K in (10, 40):
                top = order[:K]
                for h in (60, 0):
                    f = np.nanmean(fwd[h][top])
                    if np.isfinite(f) and f != 0: out[(K, pool, h)][i] = D.move(i, 929, np.sign(f), h)
    return out


def t_ghost(D, rng):
    keys = [(ref, T, h) for ref in ("yday", "lastwk") for T in (960, 1080, 1200) for h in (60, 0)]; out = {k: nanarr(D.n) for k in keys}
    lags = {"yday": D.lag(1), "lastwk": D.lag(7)}
    for ref in ("yday", "lastwk"):
        lg = lags[ref]
        for i in range(D.n):
            k = lg[i] if rng is None else (i - int(rng.integers(2, 31)) if lg[i] >= 0 and i >= 31 else -1)
            if k < 0: continue
            for T in (960, 1080, 1200):
                d = np.sign(D.c[k, T] + D.adj(i, k) - D.c[i, T])                       # + = toward the ghost
                for h in (60, 0): out[(ref, T, h)][i] = D.move(i, T, d, h)
    return out


def t_mirror(D, rng):
    keys = [(p, k, ) for p in (540, 930) for k in (15, 30, 60, 120)]; out = {kk: nanarr(D.n) for kk in keys}
    for i in range(D.n):
        for p in (540, 930):
            pv = p if rng is None else int(rng.integers(960, 1150))
            for k in (15, 30, 60, 120):
                s = np.sign(D.c[i, pv - 1] - D.c[i, pv - 1 - k])
                out[(p, k)][i] = D.move(i, pv - 1, s, k)                                  # + = continue, - = mirror
    return out


def t_fibtime(D, rng):
    offs = (21, 34, 55, 89, 144)
    keys = [(o, lb, h) for o in offs for lb in ("open", "15m") for h in (15, 60)]; out = {k: nanarr(D.n) for k in keys}
    for i in range(D.n):
        for o in offs:
            oo = o if rng is None else o + int(rng.choice([-6, -4, 4, 6]))
            m = 930 + oo
            for lb in ("open", "15m"):
                ref = D.c[i, 929] if lb == "open" else D.c[i, m - 16]
                s = np.sign(D.c[i, m - 1] - ref)
                for h in (15, 60): out[(o, lb, h)][i] = D.move(i, m - 1, -s, h)           # + = fade works
    return out


def t_xclock(D, rng):
    keys = [(ref, ex, h) for ref in ("yday", "lastwk") for ex in ("high", "low") for h in (30, 120)]; out = {k: nanarr(D.n) for k in keys}
    lags = {"yday": D.lag(1), "lastwk": D.lag(7)}
    for ref in ("yday", "lastwk"):
        lg = lags[ref]
        for i in range(D.n):
            k = lg[i]
            if k < 0: continue
            for ex in ("high", "low"):
                t = int(D.hm[k] if ex == "high" else D.lm[k])
                if rng is not None: t = int(rng.integers(60, 1260))
                if t < 60 or t > 1260: continue
                s = np.sign(D.c[i, t] - D.c[i, t - 60])
                for h in (30, 120): out[(ref, ex, h)][i] = D.move(i, t, -s, h)            # + = fade works
    return out


def t_rvol(D, rng):
    keys = [(x, h) for x in (2.0, 3.0) for h in (30, 120)]; out = {k: nanarr(D.n) for k in keys}
    V5 = D.v.reshape(D.n, 276, 5).sum(2)
    if V5.sum() == 0: return out
    cs = np.cumsum(np.vstack([np.zeros((1, 276)), V5]), 0); B = np.full_like(V5, np.nan)
    B[20:] = (cs[20:-1] - cs[:-21]) / 20
    if rng is not None: B = np.roll(B, -12, axis=1)
    O5, C5 = D.o[:, ::5], D.c[:, 4::5]
    for i in range(20, D.n):
        rv = V5[i, 187:222] / np.where(B[i, 187:222] > 0, B[i, 187:222], np.nan)
        for x in (2.0, 3.0):
            q = np.flatnonzero(rv >= x)
            if not len(q): continue
            b = 187 + int(q[0]); d = np.sign(C5[i, b] - O5[i, b])
            for h in (30, 120): out[(x, h)][i] = D.move(i, 5 * b + 4, d, h)
    return out


def calendar_flags(dates):
    d = pd.DatetimeIndex(dates); n = len(d); ym = d.year * 12 + d.month
    first = np.r_[False, ym[1:] != ym[:-1]]; last = np.r_[ym[1:] != ym[:-1], False]     # edges of the data: unknown -> no flag
    tom = last | first | np.r_[False, first[:-1]] | np.r_[False, False, first[:-2]]
    third_fri = (d.weekday == 4) & (d.day >= 15) & (d.day <= 21)
    mon_after = (d.weekday == 0) & (d.day >= 18) & (d.day <= 24)
    qe = np.zeros(n, bool)
    for q in np.flatnonzero(last & np.isin(d.month, [3, 6, 9, 12])): qe[max(0, q - 2):q + 1] = True
    mid = np.zeros(n, bool)
    for y_m in np.unique(ym):
        w = np.flatnonzero((ym == y_m) & (d.day >= 15))
        if len(w): mid[w[0]] = True
    return {"tom": tom, "first": first, "last": last, "opexfri": third_fri, "opexmon": mon_after, "qend": qe, "mid": mid}


def t_calendar(D, rng):
    F = calendar_flags(D.d); out = {}
    sh = 0 if rng is None else int(rng.integers(3, 9))
    base = np.array([D.move(i, 929, 1, 0) for i in range(D.n)])
    for k, f in F.items():
        f = np.roll(f, sh); out[(k,)] = np.where(f, base, np.nan)
    return out


def t_dejavu(D, rng):
    keys = [(tol, M, h) for tol in (10, 30) for M in (5, 20) for h in (60, 0)]; out = {k: nanarr(D.n) for k in keys}
    on = np.sign(D.c[:, 929] - D.c[:, 0])
    fwd = {h: np.sign(D.c[:, EOD if h == 0 else 929 + h] - D.c[:, 929]) for h in (60, 0)}
    for i in range(300, D.n):
        ks = np.arange(max(0, i - 500), i - 5)
        P = D.c[ks, 929] + (D.G[i] - D.G[ks]); p = D.c[i, 929]
        for tol in (10, 30):
            m = ks[(np.abs(P - p) <= tol * p / 1e4) & (on[ks] == on[i])]
            for M in (5, 20):
                if len(m) < M: continue
                sel = m[-M:] if rng is None else rng.choice(ks, M, replace=False)
                for h in (60, 0):
                    v = fwd[h][sel].sum()
                    if v != 0: out[(tol, M, h)][i] = D.move(i, 929, np.sign(v), h)
    return out


THEORIES = {"PTMAP": t_ptmap, "CLOCKWICK": t_clockwick, "SWEEP": t_sweep, "SPEED": t_speed, "ECHO": t_echo, "GHOST": t_ghost,
            "MIRROR": t_mirror, "FIBTIME": t_fibtime, "XCLOCK": t_xclock, "RVOL": t_rvol, "CALENDAR": t_calendar, "DEJAVU": t_dejavu}


# ------------------------------------------------------------------------------------------------ ROUND 2: the survivor
# The one family that survived the 2.48M-theory factory: today's early move DISAGREES with yesterday's RTH candle ->
# go with today, hold to the close. Round 2 asks WHY and WHEN, each question against its own null.
# NOTE: the family was found on data up to 2021, so 2020-26 is not virgin here - the nulls decide, not the years.
TS_ = (945, 960, 990)                                    # 09:45, 10:00, 10:30


def _ys(D):
    y = np.zeros(D.n); ok = np.r_[False, np.diff(D.d.values).astype("timedelta64[D]").astype(int) <= 4]
    y[1:] = np.sign(D.c[:-1, 1319] - D.o[:-1, 930]); return np.where(ok, y, 0.0)


def _ref(D, r):
    if r == "0900": return D.o[:, 900]
    if r == "0930": return D.o[:, 930]
    if r == "1800": return D.o[:, 0]
    p = np.full(D.n, np.nan); p[1:] = D.c[:-1, 1379] + (D.G[1:] - D.G[:-1]); return p      # 'pclose'


def _ts(D, T, r="0900"):
    return np.nan_to_num(np.sign(D.c[:, T - 1] - _ref(D, r)))


def _ret(D, T, d, X=EOD):
    """bps of a trade in direction d (array) entered at the close of minute T-1, exit at minute X or 'next' (next 09:29)."""
    e = D.c[:, T - 1]
    if X == "next":
        x = np.full(D.n, np.nan); gap = np.diff(D.d.values).astype("timedelta64[D]").astype(int)
        x[:-1] = np.where(gap <= 4, D.c[1:, 929] - (D.G[1:] - D.G[:-1]), np.nan)
    else: x = D.c[:, X]
    return np.where(d != 0, d * (x - e) / D.px * 1e4, np.nan)


def _perm(D, a, rng):
    return a if rng is None else a[rng.permutation(D.n)]


def d_core(D, rng):
    ys = _perm(D, _ys(D), rng); out = {}
    for T in TS_:
        for r in ("0900", "0930", "1800", "pclose"):
            ts = _ts(D, T, r); m = (ts != 0) & (ys != 0) & (ts != ys)
            for X in (EOD, 1080): out[(T, r, X)] = np.where(m, _ret(D, T, ts, X), np.nan)
    return out


def d_agree(D, rng):
    ys = _perm(D, _ys(D), rng); out = {}
    for T in TS_:
        ts = _ts(D, T); m = (ts != 0) & (ts == ys)
        out[(T,)] = np.where(m, _ret(D, T, ts), np.nan)
    return out


def d_bigy(D, rng):
    ys0 = _ys(D); sz = np.full(D.n, np.nan); sz[1:] = np.abs(D.c[:-1, 1319] - D.o[:-1, 930]) / D.atr[1:]
    ys, sz = _perm(D, ys0, rng), _perm(D, sz, rng); out = {}
    for T in TS_:
        ts = _ts(D, T); dis = (ts != 0) & (ys != 0) & (ts != ys)
        for b, (lo, hi) in {"small": (0, .3), "mid": (.3, .6), "big": (.6, 99)}.items():
            out[(T, b)] = np.where(dis & (sz >= lo) & (sz < hi), _ret(D, T, ts), np.nan)
    return out


def d_streak(D, rng):
    y1 = _ys(D); y2 = np.r_[0.0, y1[:-1]]; st = _perm(D, np.where(y2 == 0, 0, np.where(y1 == y2, 2, 1)), rng)
    ys = _perm(D, y1, rng) if rng is not None else y1; out = {}
    for T in TS_:
        ts = _ts(D, T); dis = (ts != 0) & (ys != 0) & (ts != ys)
        for k, v in (("2-day streak", 2), ("yesterday only", 1)): out[(T, k)] = np.where(dis & (st == v), _ret(D, T, ts), np.nan)
    return out


def d_vol(D, rng):
    med = pd.Series(D.rng).rolling(60).median().shift(1).values
    reg = _perm(D, np.where(np.isfinite(med), np.where(D.atr >= med, 1, -1), 0), rng); ys = _ys(D); out = {}
    for T in TS_:
        ts = _ts(D, T); dis = (ts != 0) & (ys != 0) & (ts != ys)
        for k, v in (("calm", -1), ("wild", 1)): out[(T, k)] = np.where(dis & (reg == v), _ret(D, T, ts), np.nan)
    return out


def d_gap(D, rng):
    pc = _ref(D, "pclose"); ys = _ys(D); out = {}
    for T in TS_:
        ts = _ts(D, T); g = _perm(D, np.nan_to_num(np.sign(D.c[:, 929] - pc)), rng); dis = (ts != 0) & (ys != 0) & (ts != ys)
        for k in ("gap agrees", "gap disagrees"):
            out[(T, k)] = np.where(dis & ((g == ts) if k == "gap agrees" else (g == -ts)), _ret(D, T, ts), np.nan)
    return out


def d_weekday(D, rng):
    wd = _perm(D, D.wd.astype(float), rng); ys = _ys(D); ts = _ts(D, 945); dis = (ts != 0) & (ys != 0) & (ts != ys)
    return {(["Mon", "Tue", "Wed", "Thu", "Fri"][w],): np.where(dis & (wd == w), _ret(D, 945, ts), np.nan) for w in range(5)}


def d_exit(D, rng):
    ys = _perm(D, _ys(D), rng); out = {}
    for T in (945, 990):
        ts = _ts(D, T); m = (ts != 0) & (ys != 0) & (ts != ys)
        for name, X in (("11:00", 1020), ("12:00", 1080), ("14:00", 1200), ("15:45", EOD), ("next 09:30", "next")):
            out[(T, name)] = np.where(m, _ret(D, T, ts, X), np.nan)
    return out


ROUND2 = {"D_CORE": d_core, "D_AGREE": d_agree, "D_BIGY": d_bigy, "D_STREAK": d_streak, "D_VOL": d_vol, "D_GAP": d_gap,
          "D_WEEKDAY": d_weekday, "D_EXIT": d_exit}
ROUND1 = dict(THEORIES)
THEORIES.update(ROUND2)


# ------------------------------------------------------------------------------------------------ judging
def tstat(x):
    x = x[np.isfinite(x)]
    if len(x) < 30: return len(x), np.nan, np.nan
    sd = x.std(ddof=1)
    return len(x), float(x.mean()), float(x.mean() / sd * np.sqrt(len(x))) if sd > 0 else np.nan


def judge(D, cells):
    """-> list of combo dicts with the direction chosen on 2012-19 and net (after cost) stats in both periods."""
    a, b = (D.yr >= 2012) & (D.yr <= 2019), D.yr >= 2020; rows = []
    for k, R in cells.items():
        n0, _, t0 = tstat(R[a]); s = 1.0 if (np.isfinite(t0) and t0 >= 0) else -1.0
        N = s * R - D.costb
        nA, mA, tA = tstat(N[a]); nB, mB, tB = tstat(N[b]); yrs = []
        for y in range(2012, int(D.yr.max()) + 1):
            x = N[(D.yr == y) & np.isfinite(N)]
            yrs.append([y, int(len(x)), float(x.mean()) if len(x) else None])
        rows.append(dict(key=[str(x) for x in k], dir="follow" if s > 0 else "fade", raw_t=None if not np.isfinite(t0) else round(t0, 3),
                         n_is=nA, is_bps=None if not np.isfinite(mA) else round(mA, 3), is_t=None if not np.isfinite(tA) else round(tA, 3),
                         n_oos=nB, oos_bps=None if not np.isfinite(mB) else round(mB, 3), oos_t=None if not np.isfinite(tB) else round(tB, 3),
                         years=yrs))
    return rows


def choose(rows):
    ok = [r for r in rows if r["n_is"] >= NMIN and r["is_t"] is not None]
    return max(ok, key=lambda r: r["is_t"]) if ok else None


def run_theory(D, name, nnull):
    t0 = time.time(); f = THEORIES[name]
    rows = judge(D, f(D, None)); ch = choose(rows); nulls = []
    for q in range(nnull):
        nr = judge(D, f(D, np.random.default_rng(1000 + q))); nc = choose(nr)
        same = next((r for r in nr if ch and r["key"] == ch["key"]), None)
        nulls.append(dict(chosen=nc["key"] if nc else None, chosen_oos_t=nc["oos_t"] if nc else None,
                          same_oos_t=same["oos_t"] if same else None, same_oos_bps=same["oos_bps"] if same else None))
    alive = False
    if ch and ch["is_t"] is not None and ch["oos_t"] is not None:
        best_null = max([x["chosen_oos_t"] for x in nulls if x["chosen_oos_t"] is not None] or [-99])
        alive = ch["is_t"] >= 2 and ch["oos_t"] >= 2 and ch["oos_t"] > best_null
    return dict(id=name, combos=rows, chosen=ch, nulls=nulls, alive=bool(alive), seconds=round(time.time() - t0, 1))


def summary_line(r):
    c = r["chosen"]
    if not c: return f"{r['id']:9} no setting with {NMIN} trades in 2012-19"
    nt = [x["chosen_oos_t"] for x in r["nulls"] if x["chosen_oos_t"] is not None]
    return (f"{r['id']:9} chosen {'/'.join(c['key']):18} {c['dir']:6} | 2012-19 n {c['n_is']:5d} {c['is_bps'] if c['is_bps'] is not None else float('nan'):+7.2f} bp t {c['is_t'] if c['is_t'] is not None else float('nan'):5.2f}"
            f" | 2020-26 n {c['n_oos']:5d} {c['oos_bps'] if c['oos_bps'] is not None else float('nan'):+7.2f} bp t {c['oos_t'] if c['oos_t'] is not None else float('nan'):5.2f}"
            f" | nulls best t {max(nt) if nt else float('nan'):5.2f} | {'ALIVE' if r['alive'] else 'dead'}  ({r['seconds']:.0f}s)")


if __name__ == "__main__":
    import tb_pda as TB
    from dfr_zones import load
    args = sys.argv[1:]
    rnd = args[args.index("--round") + 1] if "--round" in args else "2"
    pick = list(ROUND1) if rnd == "1" else list(ROUND2) if rnd == "2" else list(THEORIES)
    only = args[args.index("--only") + 1].upper().split(",") if "--only" in args else pick
    nnull = int(args[args.index("--nulls") + 1]) if "--nulls" in args else 20
    S = load(); TB.prep(S); D = Data(S)
    print(f"{D.n} sessions {D.d[0].date()} .. {D.d[-1].date()}. {len(only)} theories x (real + {nnull} nulls). Values bps, cost 1 pt.\n", flush=True)
    old = {}
    if os.path.exists(OUT):
        try: old = {r["id"]: r for r in json.load(open(OUT))["theories"]}
        except Exception: old = {}
    for name in only:
        r = run_theory(D, name, nnull); old[name] = r
        print(summary_line(r), flush=True)
        json.dump(dict(updated=time.strftime("%Y-%m-%d %H:%M"), sessions=D.n, nulls=nnull, cost_pt=COST,
                       theories=[old[k] for k in THEORIES if k in old]), open(OUT, "w"))
    print(f"\nALIVE: {[k for k in THEORIES if k in old and old[k]['alive']] or 'none'}   -> results in {OUT} (Edge Lab > Creative Lab)")
