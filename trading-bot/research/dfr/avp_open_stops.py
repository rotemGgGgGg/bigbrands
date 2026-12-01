"""AVP OPEN-FAIL - ENTRY AT THE HALF and WHERE THE STOP GOES (the user's direction, 2026-12-01).

Same setup as avp_open_fail.py (open runs toward the zone above and fails -> long from the zone below, target the failed
zone; mirror for shorts). Zone colour does not matter ("blue or red, no matter"). What is opened, all in advance:
  ENTRY   near = the near edge of the zone (as before) | mid = the 0.5 of the zone
  STOP    own  = 2 ticks beyond the FAR edge of the entry zone itself (smallest)
          nnear / nmid / nfar = the near edge / the 0.5 / 2 ticks beyond the far edge of the NEXT zone
          s25 / s50 = a fixed 0.25 x S / 0.5 x S from the entry (S = the day's ladder step)
  TARGET  near / mid = the near edge / the 0.5 of the failed zone | 2R = twice the risk
  + W (5/15/30) x q (0/0.5/0.75) x side (both/long/short).   9 x 2 x 6 x 3 x 3 = 972 settings.
Fill = 2 ticks through the entry, first fill of the day wins, flat 15:45, cost 1 pt (2.25 shown), risk >= 4 pt.
PROTOCOL as avp_open_factory.py: best 2012-19 t (>= 60 trades) is CHOSEN, judged once on 2020-26; FAMILY NULL x 20 =
the whole 972-setting search on zones moved +/-0.25-0.75 S per day. LEAD = t >= 2.5, R > 0 at 2.25 pt, family p <= 0.05.
Also printed (information, not selection): 2012-19 avg R by STOP type and by ENTRY type over all settings - where the
stop goes, on its own.

    python dfr\\avp_open_stops.py          (~3-10 minutes)

RESULT (user's PC, 2026-12-01): every stop type loses on average in 2012-19 (own -0.18R, s25 -0.26R ... nfar -0.10R:
  the wider the stop, the less it loses - noise, not an edge); mid entry -0.13R vs near -0.15R. Best 2012-19 t 1.90
  (30m q.75 near s50 mid long) -> 2020-26 -0.182R, t -1.62. Family null best +2.25, p 0.95. NO EDGE.
"""
import itertools, numpy as np, pandas as pd
import ote_core as K
from avp_open_fail import TICK, EOD, OPEN, MIN_RISK, WS, QS, load_all
from avp_open_factory import zones, tstat

ENTRIES, STOPS, TGTS, SIDES, NNULL, MIN_N = ("near", "mid"), ("own", "nnear", "nmid", "nfar", "s25", "s50"), ("near", "mid", "2R"), ("both", "long", "short"), 20, 60


def sides(s, W, q, off=0.0):
    """-> armed sides [(d, entry zone, next zone or None, failed zone)] in LONG coordinates flipped by d."""
    Z = zones(s, off); j0 = OPEN + W
    h, l, c, o = s["h"], s["l"], s["c"], s["o"]
    p0, o0 = float(c[j0 - 1]), float(o[OPEN]); hi, lo = float(h[OPEN:j0].max()), float(l[OPEN:j0].min())
    up = [k for k, z in enumerate(Z) if z[0] > p0]; dn = [k for k, z in enumerate(Z) if z[1] < p0]
    if not up or not dn: return []
    a, b = up[0], dn[-1]; A, B = Z[a], Z[b]; out = []
    if hi < A[0] and (q == 0 or (A[0] > o0 and hi - o0 >= q * (A[0] - o0))):
        out.append((1, B, Z[b - 1] if b >= 1 else None, A))
    if lo > B[1] and (q == 0 or (B[1] < o0 and o0 - lo >= q * (o0 - B[1]))):
        out.append((-1, A, Z[a + 1] if a + 1 < len(Z) else None, B))
    return out


def levels(d, E, N, T, Sx, entry, stop, tgt):
    """-> (entry, stop, target) or None. d = +1 long: E below price, N below E, T above."""
    near = lambda z: z[1] if d == 1 else z[0]                  # the edge price meets first
    far = lambda z: z[0] if d == 1 else z[1]
    mid = lambda z: (z[0] + z[1]) / 2
    e = near(E) if entry == "near" else mid(E)
    if stop == "own": st = far(E) - d * 2 * TICK
    elif stop in ("nnear", "nmid", "nfar"):
        if N is None: return None
        st = near(N) - d * 2 * TICK if stop == "nnear" else mid(N) if stop == "nmid" else far(N) - d * 2 * TICK
    else: st = e - d * (0.25 if stop == "s25" else 0.5) * Sx
    risk = d * (e - st)
    if risk < MIN_RISK: return None
    tp = (T[0] if d == 1 else T[1]) if tgt == "near" else mid(T) if tgt == "mid" else e + d * 2 * risk
    if d * (tp - e) <= 0: return None
    return e, st, tp


def table(S, idx, offs=None):
    rows = []
    for W in WS:
        for q in QS:
            j0 = OPEN + W
            for i in idx:
                s = S[i]; h, l = s["h"], s["l"]
                for d, E, N, T in sides(s, W, q, 0.0 if offs is None else offs[i]):
                    for en in ENTRIES:
                        e0 = (E[1] if d == 1 else E[0]) if en == "near" else (E[0] + E[1]) / 2
                        x = np.flatnonzero(l[j0:EOD] <= e0 - 2 * TICK) if d == 1 else np.flatnonzero(h[j0:EOD] >= e0 + 2 * TICK)
                        if not len(x): continue
                        j = j0 + int(x[0])
                        for sp in STOPS:
                            for tg in TGTS:
                                L = levels(d, E, N, T, float(s["Sx"]), en, sp, tg)
                                if L is None: continue
                                e, st, tp = L; pts, _ = K.exit_trade(s, j, d, e, st, tp, EOD)
                                rows.append((W, q, en, sp, tg, i, s["d"].year, d, j, pts, abs(e - st)))
    return pd.DataFrame(rows, columns=["W", "q", "en", "sp", "tg", "i", "year", "d", "j", "pts", "risk"])


def settings(): return list(itertools.product(WS, QS, ENTRIES, STOPS, TGTS, SIDES))


def pick(T, st, cost):
    W, q, en, sp, tg, side = st
    x = T[(T.W == W) & (T.q == q) & (T.en == en) & (T.sp == sp) & (T.tg == tg)]
    if side != "both": x = x[x.d == (1 if side == "long" else -1)]
    x = x.sort_values(["i", "j"]).drop_duplicates("i")
    return x.assign(R=(x.pts - cost) / x.risk)


def search(T, cost=1.0):
    IS = T[T.year <= 2019]; out = []
    for st in settings():
        x = pick(IS, st, cost)
        if len(x) >= MIN_N:
            t = tstat(x.R)
            if not np.isnan(t): out.append((t, st))
    return sorted(out, key=lambda o: -o[0])


def judge(T, st, cost=1.0):
    x = pick(T[T.year >= 2020], st, cost)
    return dict(n=len(x), R=float(x.R.mean()) if len(x) else np.nan, win=100 * float((x.R > 0).mean()) if len(x) else np.nan, t=tstat(x.R))


if __name__ == "__main__":
    S = load_all(); idx = [k for k, s in enumerate(S) if s["d"].year >= 2012]
    print(f"{len(idx)} sessions, {len(settings())} settings. Building ...", flush=True)
    T = table(S, idx); T["R"] = (T.pts - 1.0) / T.risk; IS = T[T.year <= 2019]
    print("\n2012-19 avg R by STOP (all settings, information only):  " + "  ".join(f"{k}:{v:+.3f}" for k, v in IS.groupby("sp").R.mean().items()))
    print("2012-19 avg R by ENTRY:                                   " + "  ".join(f"{k}:{v:+.3f}" for k, v in IS.groupby("en").R.mean().items()))
    print("2012-19 avg risk pts by STOP:                             " + "  ".join(f"{k}:{v:.1f}" for k, v in IS.groupby("sp").risk.mean().items()))
    ranked = search(T)
    print(f"\n{len(ranked)} settings with >= {MIN_N} trades in 2012-19.\n TOP 10 on 2012-19 (W q entry stop target side) | 2012-19 t | 2020-26: n  avgR  win%  t")
    for t_is, st in ranked[:10]:
        j = judge(T, st)
        print(f"  {st[0]:2d} {st[1]:.2f} {st[2]:4} {st[3]:5} {st[4]:4} {st[5]:5} | {t_is:6.2f} | {j['n']:4d} {j['R']:+.3f} {j['win']:5.1f} {j['t']:5.2f}")
    best = ranked[0][1]; real = judge(T, best); c2 = judge(T, best, 2.25)
    y = pick(T, best, 1.0).groupby("year").R.sum()
    print(f"\nCHOSEN {best}: 2020-26 n {real['n']}  avg R {real['R']:+.3f}  win {real['win']:.1f}%  t {real['t']:.2f}  | 2.25 pt: avg R {c2['R']:+.3f}")
    print(" year: " + "  ".join(f"{yr}:{v:+.1f}R" for yr, v in y.items()))
    print(f"\nFAMILY NULL x {NNULL} ...", flush=True)
    nt = []
    for r in range(NNULL):
        rng = np.random.default_rng(1300 + r)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(S[i]["Sx"]) for i in idx}
        Tn = table(S, idx, offs); rn = search(Tn)
        if rn: nt.append(judge(Tn, rn[0][1])["t"])
        print(f"   null {r + 1:2d}: chose {rn[0][1] if rn else None} -> 2020-26 t {nt[-1] if rn else float('nan'):+.2f}", flush=True)
    nt = np.array([v for v in nt if not np.isnan(v)]); p = float((nt >= real["t"]).mean()) if len(nt) else np.nan
    print(f"   null chosen 2020-26 t: mean {nt.mean():+.2f}, best {nt.max():+.2f}   real {real['t']:+.2f}  ->  family p = {p:.2f}")
    ok = real["t"] >= 2.5 and c2["R"] > 0 and p <= 0.05
    print("VERDICT: " + ("LEAD - entry/stop placement beats luck's best of the same search" if ok else
                        "NO EDGE - the best entry/stop placement is no better than the best one luck finds"))
