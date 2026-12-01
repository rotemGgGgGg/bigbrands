"""AVP OPEN-FAIL FACTORY - the user's idea: the plain rule (avp_open_fail.py) has no edge, but maybe it lives in WHICH
zones (colour / level), WHICH R:R and WHICH side. Every combination is opened in advance, nothing is added after.

Base setup = avp_open_fail.py (open runs toward the zone above, fails -> limit at the zone below, stop at the next zone
below, target = the failed zone; mirror for shorts). Each side is a candidate; filters pick candidates; if a long and a
short both pass on one day, the first fill wins (one trade a day).
Grid, 1,728 settings = W (5/15/30 min) x q (0/0.5/0.75) x ENTRY colour (any/red/green/blue) x TARGET colour
(any/red/green/blue) x min planned R:R (0/1.5/2/3) x side (both/long/short).
  colour of a zone: blue = the blue zone (or any merged zone that contains it), red = an upper ladder line (L+),
  green = a lower ladder line (L-).
PROTOCOL
  1. 2012-19: every setting with >= 60 trades, ranked by t of R (1 pt cost). The best is CHOSEN.
  2. 2020-26: the chosen setting, once. Also the top 10 of 2012-19 (information only).
  3. FAMILY NULL x 20: the WHOLE search again on zones moved +/-0.25-0.75 S per day (same ladder, wrong place). Each null
     search picks its own 2012-19 best and is judged on 2020-26 the same way. p = share of null searches whose chosen
     2020-26 t >= the real one. This is what makes 1,728 tries honest: luck gets 1,728 tries too.
LEAD = chosen 2020-26 t >= 2.5 AND avg R > 0 at 2.25 pt AND family p <= 0.05.

    python dfr\\avp_open_factory.py          (~2 minutes)

RESULT (user's PC, 2026-12-01): 324 settings with >= 60 trades; best 2012-19 t only 1.40 (30m, q .5, green entry, >= 1.5R,
  long) -> 2020-26 n 62, +0.138R, t 0.58. Family null: luck's chosen 2020-26 t mean -0.20, best +1.17 -> p 0.20. NO EDGE.
  The open-fail setup is closed as a rule; only the live journal (avp_journal.csv) can still show discretion adds edge.
"""
import itertools, numpy as np, pandas as pd
import tb_pda as TB
import ote_core as K
from avp_open_fail import TICK, EOD, OPEN, MIN_RISK, WS, QS, load_all

COLS, RRS, SIDES, NNULL, MIN_N = ("any", "red", "green", "blue"), (0.0, 1.5, 2.0, 3.0), ("both", "long", "short"), 20, 60


def zones(s, off=0.0):
    """sorted, merged [(lo, hi, colour)]."""
    Z = sorted((a + off, b + off, n) for n, a, b in TB.avp_zones(s)); out = [[Z[0][0], Z[0][1], {Z[0][2]}]]
    for a, b, n in Z[1:]:
        if a <= out[-1][1]: out[-1][1] = max(out[-1][1], b); out[-1][2].add(n)
        else: out.append([a, b, {n}])
    col = lambda ns: "blue" if "blue" in ns else ("red" if any(x.startswith("+") for x in ns) else "green")
    return [(a, b, col(ns)) for a, b, ns in out]


def candidates(s, W, q, off=0.0):
    """-> [(d, entry colour, target colour, rr, fill minute, gross pts, risk)] - every armed side that filled."""
    Z = zones(s, off); j0 = OPEN + W
    h, l, c, o = s["h"], s["l"], s["c"], s["o"]
    p0, o0 = float(c[j0 - 1]), float(o[OPEN]); hi, lo = float(h[OPEN:j0].max()), float(l[OPEN:j0].min())
    up = [k for k, z in enumerate(Z) if z[0] > p0]; dn = [k for k, z in enumerate(Z) if z[1] < p0]
    if not up or not dn: return []
    a, b = up[0], dn[-1]; A, B = Z[a], Z[b]; P = []
    if hi < A[0] and (q == 0 or (A[0] > o0 and hi - o0 >= q * (A[0] - o0))) and b >= 1:
        P.append((1, B[1], Z[b - 1][1] - 2 * TICK, A[0], B[2], A[2]))
    if lo > B[1] and (q == 0 or (B[1] < o0 and o0 - lo >= q * (o0 - B[1]))) and a + 1 < len(Z):
        P.append((-1, A[0], Z[a + 1][0] + 2 * TICK, B[1], A[2], B[2]))
    out = []
    for d, e, st, tp, ce, ct in P:
        risk = abs(e - st)
        if risk < MIN_RISK: continue
        x = np.flatnonzero(l[j0:EOD] <= e - 2 * TICK) if d == 1 else np.flatnonzero(h[j0:EOD] >= e + 2 * TICK)
        if not len(x): continue
        j = j0 + int(x[0]); pts, _ = K.exit_trade(s, j, d, e, st, tp, EOD)
        out.append((d, ce, ct, abs(tp - e) / risk, j, pts, risk))
    return out


def table(S, idx, offs=None):
    rows = []
    for W in WS:
        for q in QS:
            for i in idx:
                for r in candidates(S[i], W, q, 0.0 if offs is None else offs[i]):
                    rows.append((W, q, i, S[i]["d"].year) + r)
    return pd.DataFrame(rows, columns=["W", "q", "i", "year", "d", "ce", "ct", "rr", "j", "pts", "risk"])


def settings():
    return list(itertools.product(WS, QS, COLS, COLS, RRS, SIDES))


def pick(T, st, cost):
    """the trades of one setting (first fill per day), R after cost."""
    W, q, ce, ct, rr, side = st
    x = T[(T.W == W) & (T.q == q) & (T.rr >= rr)]
    if ce != "any": x = x[x.ce == ce]
    if ct != "any": x = x[x.ct == ct]
    if side != "both": x = x[x.d == (1 if side == "long" else -1)]
    x = x.sort_values(["i", "j"]).drop_duplicates("i")
    return x.assign(R=(x.pts - cost) / x.risk)


def tstat(r):
    return float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))) if len(r) >= 10 and r.std(ddof=1) > 0 else np.nan


def search(T, cost=1.0):
    """-> list of (IS t, setting) for settings with >= MIN_N trades in 2012-19, best first."""
    IS = T[T.year <= 2019]; out = []
    for st in settings():
        x = pick(IS, st, cost)
        if len(x) >= MIN_N: out.append((tstat(x.R), st))
    return sorted([o for o in out if not np.isnan(o[0])], key=lambda o: -o[0])


def judge(T, st, cost=1.0):
    x = pick(T[T.year >= 2020], st, cost)
    return dict(n=len(x), R=float(x.R.mean()) if len(x) else np.nan, win=100 * float((x.R > 0).mean()) if len(x) else np.nan, t=tstat(x.R))


if __name__ == "__main__":
    S = load_all(); idx = [k for k, s in enumerate(S) if s["d"].year >= 2012]
    print(f"{len(idx)} sessions, {len(settings())} settings. Building the candidate table ...", flush=True)
    T = table(S, idx); ranked = search(T)
    print(f"{len(ranked)} settings with >= {MIN_N} trades in 2012-19.\n")
    print(" TOP 10 on 2012-19 (W q entry target minRR side) | 2012-19 t | 2020-26: n  avgR  win%  t")
    for t_is, st in ranked[:10]:
        j = judge(T, st)
        print(f"  {st[0]:2d} {st[1]:.2f} {st[2]:5} {st[3]:5} {st[4]:.1f} {st[5]:5} | {t_is:6.2f} | {j['n']:4d} {j['R']:+.3f} {j['win']:5.1f} {j['t']:5.2f}")
    best = ranked[0][1]; real = judge(T, best); c2 = judge(T, best, 2.25)
    x = pick(T, best, 1.0); y = x.groupby("year").R.sum()
    print(f"\nCHOSEN {best}: 2020-26 n {real['n']}  avg R {real['R']:+.3f}  win {real['win']:.1f}%  t {real['t']:.2f}  | 2.25 pt: avg R {c2['R']:+.3f}")
    print(" year: " + "  ".join(f"{yr}:{v:+.1f}R" for yr, v in y.items()))
    print(f"\nFAMILY NULL x {NNULL}: the whole {len(settings())}-setting search on shifted zones ...", flush=True)
    nt = []
    for r in range(NNULL):
        rng = np.random.default_rng(900 + r)
        offs = {i: rng.choice([-1, 1]) * rng.uniform(0.25, 0.75) * float(S[i]["Sx"]) for i in idx}
        Tn = table(S, idx, offs); rn = search(Tn)
        if rn: nt.append(judge(Tn, rn[0][1])["t"])
        print(f"   null {r + 1:2d}: chose {rn[0][1] if rn else None} -> 2020-26 t {nt[-1] if rn else float('nan'):+.2f}", flush=True)
    nt = np.array([v for v in nt if not np.isnan(v)]); p = float((nt >= real["t"]).mean()) if len(nt) else np.nan
    print(f"   null chosen 2020-26 t: mean {nt.mean():+.2f}, best {nt.max():+.2f}   real {real['t']:+.2f}  ->  family p = {p:.2f}")
    ok = real["t"] >= 2.5 and c2["R"] > 0 and p <= 0.05
    print("VERDICT: " + ("LEAD - a zone/R:R/side combination beats luck's best of the same search" if ok else
                        "NO EDGE - the best combination is no better than the best one luck finds"))
