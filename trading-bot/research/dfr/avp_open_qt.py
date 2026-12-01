"""AVP OPEN-FAIL x QT FVG - the user's combination (2026-12-01): the AVP open-fail entry only when a live QT FVG sits in
the entry zone. The QT FVG indicator (qt_fvg_1m.pine), as its author describes it:
  1-minute 3-bar FVG: bullish low[k] > high[k-2] (zone high[k-2]..low[k]); bearish high[k] < low[k-2] (zone high[k]..low[k-2]).
  Quarter of a minute t: q = floor((t - 18:00 NY) / 5.625 min) mod 4 + 1;  pi(q) = q + 2 mod 4  (1<->3, 2<->4).
  A gap is shown only if its birth quarter is the LIVE quarter or pi(live), it is not inverted (bullish: a close below
  its bottom; bearish: a close above its top) and it is younger than 6 hours.
FILTER at the fill minute j of the AVP limit (everything known before minute j):
  none = no condition (= avp_open_stops.py)
  any  = an un-inverted same-direction gap (bullish for a long) born before j, < 6 h old, overlapping the entry zone
  qt   = the same, AND its birth quarter is q(j) or pi(q(j))   <- the indicator's rule
'any' vs 'qt' isolates the quarter rule; 'none' vs 'any' isolates the gap.
Grid = avp_open_stops.py's 972 settings x 3 filters = 2,916. Protocol as there: best 2012-19 t (>= 60 trades) chosen,
judged once on 2020-26, FAMILY NULL x 20 (the whole search on AVP zones moved +/-0.25-0.75 S per day; gaps stay real).
Also printed: the best 'qt' and the best 'any' settings on 2012-19 and how they do on 2020-26.

    python dfr\\avp_open_qt.py          (~20-40 minutes)

RESULT (user's PC, 2026-12-01): 2012-19 avg R over all settings: no gap -0.140, gap in zone -0.154, QT gap -0.130,
  gap but not QT -0.207 (QT picks less-bad gaps, but every bucket loses). Best 'qt' 2012-19 t 1.63 -> 2020-26 -0.137R t -0.85.
  Chosen overall = the no-gap setting of avp_open_stops (2020-26 -0.182R). Family null best +1.03, p 0.85. NO EDGE.
  The AVP open-fail family (plain, 1:2, colours, half entry, stops, QT FVG) is closed; only the live journal remains.
"""
import itertools, numpy as np, pandas as pd
import ote_core as K
import avp_open_stops as B
from avp_open_fail import TICK, EOD, OPEN, WS, QS, load_all
from avp_open_factory import tstat

FVGS, QMIN, HOLD, NNULL, MIN_N = ("none", "any", "qt"), 5.625, 360, 20, 60
QTR = (np.floor(np.arange(1380) / QMIN) % 4 + 1).astype(int)          # quarter of each minute since 18:00
PI = {1: 3, 2: 4, 3: 1, 4: 2}


def gaps(s):
    """-> {+1: (born, lo, hi, inverted-at), -1: ...} for the session (born = the minute the 3rd bar closes)."""
    h, l, c = s["h"].astype(float), s["l"].astype(float), s["c"].astype(float); out = {}
    for d in (1, -1):
        k = np.flatnonzero(l[2:] > h[:-2]) + 2 if d == 1 else np.flatnonzero(h[2:] < l[:-2]) + 2
        lo = h[k - 2] if d == 1 else h[k]; hi = l[k] if d == 1 else l[k - 2]
        inv = np.full(len(k), 10 ** 6)
        for n, (kk, a, b) in enumerate(zip(k, lo, hi)):
            x = np.flatnonzero(c[kk + 1:] < a) if d == 1 else np.flatnonzero(c[kk + 1:] > b)
            if len(x): inv[n] = kk + 1 + int(x[0])
        out[d] = (k, lo, hi, inv)
    return out


def flags(G, d, E, j):
    """(any, qt) at fill minute j for side d and entry zone E = (lo, hi, ...)."""
    k, lo, hi, inv = G[d]
    m = (k < j) & (k >= j - HOLD) & (inv >= j) & (lo <= E[1]) & (hi >= E[0])
    if not m.any(): return False, False
    q = QTR[min(j, 1379)]
    return True, bool(np.isin(QTR[k[m]], (q, PI[q])).any())


def table(S, idx, offs=None, GC=None):
    rows = []
    for W in WS:
        for q in QS:
            j0 = OPEN + W
            for i in idx:
                s = S[i]; h, l = s["h"], s["l"]
                for d, E, N, T in B.sides(s, W, q, 0.0 if offs is None else offs[i]):
                    for en in B.ENTRIES:
                        e0 = (E[1] if d == 1 else E[0]) if en == "near" else (E[0] + E[1]) / 2
                        x = np.flatnonzero(l[j0:EOD] <= e0 - 2 * TICK) if d == 1 else np.flatnonzero(h[j0:EOD] >= e0 + 2 * TICK)
                        if not len(x): continue
                        j = j0 + int(x[0]); fa, fq = flags(GC[i], d, E, j)
                        for sp in B.STOPS:
                            for tg in B.TGTS:
                                L = B.levels(d, E, N, T, float(s["Sx"]), en, sp, tg)
                                if L is None: continue
                                e, st, tp = L; pts, _ = K.exit_trade(s, j, d, e, st, tp, EOD)
                                rows.append((W, q, en, sp, tg, i, s["d"].year, d, j, pts, abs(e - st), fa, fq))
    return pd.DataFrame(rows, columns=["W", "q", "en", "sp", "tg", "i", "year", "d", "j", "pts", "risk", "fa", "fq"])


def settings(): return list(itertools.product(WS, QS, B.ENTRIES, B.STOPS, B.TGTS, B.SIDES, FVGS))


def pick(T, st, cost):
    x = B.pick(T, st[:6], cost)
    return x[x.fa] if st[6] == "any" else x[x.fq] if st[6] == "qt" else x


def pick_first(T, st, cost):
    """filter BEFORE the one-trade-a-day rule: a day whose first fill has no gap can still trade a later qualifying fill."""
    W, q, en, sp, tg, side, fv = st
    x = T[(T.W == W) & (T.q == q) & (T.en == en) & (T.sp == sp) & (T.tg == tg)]
    if side != "both": x = x[x.d == (1 if side == "long" else -1)]
    if fv == "any": x = x[x.fa]
    elif fv == "qt": x = x[x.fq]
    x = x.sort_values(["i", "j"]).drop_duplicates("i")
    return x.assign(R=(x.pts - cost) / x.risk)


def search(T, cost=1.0, only=None):
    IS = T[T.year <= 2019]; out = []
    for st in settings():
        if only and st[6] != only: continue
        x = pick_first(IS, st, cost)
        if len(x) >= MIN_N:
            t = tstat(x.R)
            if not np.isnan(t): out.append((t, st))
    return sorted(out, key=lambda o: -o[0])


def judge(T, st, cost=1.0):
    x = pick_first(T[T.year >= 2020], st, cost)
    return dict(n=len(x), R=float(x.R.mean()) if len(x) else np.nan, win=100 * float((x.R > 0).mean()) if len(x) else np.nan, t=tstat(x.R))


if __name__ == "__main__":
    S = load_all(); idx = [k for k, s in enumerate(S) if s["d"].year >= 2012]
    print(f"{len(idx)} sessions, {len(settings())} settings. Gaps ...", flush=True)
    GC = {i: gaps(S[i]) for i in idx}
    print("Building ...", flush=True)
    T = table(S, idx, GC=GC); T["R"] = (T.pts - 1.0) / T.risk; IS = T[T.year <= 2019]
    print("\n2012-19 avg R, all settings (information): no gap {:+.3f}  | gap in zone {:+.3f}  | QT gap in zone {:+.3f}  | gap but not QT {:+.3f}".format(
        IS.R.mean(), IS[IS.fa].R.mean(), IS[IS.fq].R.mean(), IS[IS.fa & ~IS.fq].R.mean()))
    ranked = search(T)
    print(f"\n{len(ranked)} settings with >= {MIN_N} trades in 2012-19.\n TOP 10 on 2012-19 (W q entry stop target side fvg) | 2012-19 t | 2020-26: n  avgR  win%  t")
    for t_is, st in ranked[:10]:
        j = judge(T, st)
        print(f"  {st[0]:2d} {st[1]:.2f} {st[2]:4} {st[3]:5} {st[4]:4} {st[5]:5} {st[6]:4} | {t_is:6.2f} | {j['n']:4d} {j['R']:+.3f} {j['win']:5.1f} {j['t']:5.2f}")
    for f in ("qt", "any"):
        r = search(T, only=f)
        if r: j = judge(T, r[0][1]); print(f" best '{f}' on 2012-19: {r[0][1]} t {r[0][0]:.2f} -> 2020-26 n {j['n']} R {j['R']:+.3f} t {j['t']:.2f}")
    best = ranked[0][1]; real = judge(T, best); c2 = judge(T, best, 2.25)
    y = pick_first(T, best, 1.0).groupby("year").R.sum()
    print(f"\nCHOSEN {best}: 2020-26 n {real['n']}  avg R {real['R']:+.3f}  win {real['win']:.1f}%  t {real['t']:.2f}  | 2.25 pt: avg R {c2['R']:+.3f}")
    print(" year: " + "  ".join(f"{yr}:{v:+.1f}R" for yr, v in y.items()))
    print(f"\nFAMILY NULL x {NNULL} (AVP zones moved, gaps real) ...", flush=True)
    nt = []
    for r in range(NNULL):
        rng = np.random.default_rng(1700 + r)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(S[i]["Sx"]) for i in idx}
        Tn = table(S, idx, offs, GC); rn = search(Tn)
        if rn: nt.append(judge(Tn, rn[0][1])["t"])
        print(f"   null {r + 1:2d}: chose {rn[0][1] if rn else None} -> 2020-26 t {nt[-1] if rn else float('nan'):+.2f}", flush=True)
    nt = np.array([v for v in nt if not np.isnan(v)]); p = float((nt >= real["t"]).mean()) if len(nt) else np.nan
    print(f"   null chosen 2020-26 t: mean {nt.mean():+.2f}, best {nt.max():+.2f}   real {real['t']:+.2f}  ->  family p = {p:.2f}")
    ok = real["t"] >= 2.5 and c2["R"] > 0 and p <= 0.05
    print("VERDICT: " + ("LEAD - AVP + QT FVG beats luck's best of the same search" if ok else
                        "NO EDGE - the best AVP + FVG setting is no better than the best one luck finds"))
