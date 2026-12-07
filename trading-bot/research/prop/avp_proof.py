"""AVP PIERCE - PROOF (round 38). Three tests with pass / fail rules FIXED IN ADVANCE (5 Dec 2026), before any result:
Book = v1 (NQ, all zones, windows 10:00 = 09:45-10:05 and 11-13), stop 0.4 S, target 1.5 x stop, pierce 30 min, hold 90 min,
cost 0.5 pt, fill minute: stop only. P0 first: this file's own simulator must reproduce avp_engine2.py's v1 trades exactly.

P1 WHY ~0 BEFORE 2023?  per year 2011-26: trades, net R, gross R (no cost), median stop pts, cost as % of the stop,
   relative S (S / price), 10:00 volume. Explanations, checked on 2011-22:
     cost   gross R >= +0.10 with t >= 1.5 and >= 100 trades, while net R < +0.10 -> fixed 0.5 pt cost ate a real edge
     regime trades on days whose relative S is inside the 2023-26 middle 50%: >= 30 trades, R >= +0.10, t >= 1.5
   PASS = at least one explanation holds. FAIL = neither -> 2023-26 may be luck; do not scale up.
P2 EXECUTION (no tick history for 2011-26, so 1-min worst cases):
     fill needs price to trade 0 / 1 / 2 / 4 ticks THROUGH the limit (touch-only fills dropped: adverse selection)
     stop slips 0 / 1 / 2 ticks; cost 0.5 / 1.0 pt
   PASS = realistic case (1 tick through, 1 tick stop slip, 0.5 pt) keeps 2023-26 avg R >= +0.10.
P3 ROBUSTNESS: each parameter alone moved -20% / +20%: stop, target, ladder width (lambda), zone half-height,
   window width, pierce minutes, hold minutes.
   PASS = no single move takes 2023-26 avg R to <= 0 or below half of the base R.
Results also shown for 2025-26 alone (the judge years). Criteria are NOT changed after the run.
    python prop\\avp_proof.py     (~20-40 min)  -> prop\\avp_proof_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import avp10
from avp10 import zones, J
import avp_engine as E
import avp_engine2 as E2
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, EXITMAX, TICK = J(9, 30), J(15, 55), 0.25
BASE = dict(stop=0.4, tgt=1.5, lam=avp10.LAMR, hh=avp10.HH, wscale=1.0, pierce=30, hold=90, through=0, slip=0, cost=0.5)
V1 = [("all", (J(9, 45), J(10, 5))), ("all", (J(11, 0), J(13, 0)))]


def scale_win(win, f):
    a, b = win; c = (a + b) / 2; w = (b - a) * f / 2
    return int(round(c - w)), int(round(c + w))


def setup(s, Z, names, win, pierce, through):
    """avp_engine.setup with pierce minutes and a trade-through requirement (through = 0 -> the original rule)"""
    h, l, c = s["h"], s["l"], s["c"]; a, b = win; best = None
    for n in names:
        lo, hi = Z[n]
        for m in range(R0, b):
            if h[m] >= lo and l[m] <= hi:
                if m < a or lo <= c[m - 1] <= hi: break
                side = -1 if c[m - 1] < lo else 1; far = hi if side == -1 else lo
                for k in range(m, min(m + pierce, EXITMAX)):
                    hit = ((h[k] > far) if side == -1 else (l[k] < far)) if through == 0 else ((h[k] >= far + through) if side == -1 else (l[k] <= far - through))
                    if hit:
                        if best is None or k < best[0]: best = (k, far, side, m, n)
                        break
                break
    return best


def sim(s, k, e, side, sl, tp, end, cost, slip):
    h, l, c = s["h"], s["l"], s["c"]
    for j in range(k, end):
        if ((e - l[j]) if side == 1 else (h[j] - e)) >= sl: return (-sl - slip - cost) / sl
        if j > k and ((h[j] - e) if side == 1 else (e - l[j])) >= tp: return (tp - cost) / sl
    return ((c[end - 1] - e) * side - cost) / sl


def book(S, p, years=(2023, 2026), legs=V1):
    """-> DataFrame of the book's trades under parameters p"""
    avp10.LAMR, avp10.HH = p["lam"], p["hh"]
    rows = []
    try:
        for i in range(6, len(S)):
            s = S[i]; y = s["d"].year
            if not years[0] <= y <= years[1]: continue
            Z, Sd = zones(s)
            for zs, win in legs:
                st = setup(s, Z, E.SETS[zs], scale_win(win, p["wscale"]), p["pierce"], p["through"])
                if not st: continue
                k, far, side = st[:3]; sl = p["stop"] * Sd; end = min(k + p["hold"], EXITMAX)
                rows.append(dict(i=i, year=y, win=win[0], R=sim(s, k, far, side, sl, p["tgt"] * sl, end, p["cost"], p["slip"]),
                                 G=sim(s, k, far, side, sl, p["tgt"] * sl, end, 0.0, 0.0), sl=sl, rel=Sd / float(s["C"]),
                                 vol=float(s["v"][J(9, 45):J(10, 5)].sum())))
    finally:
        avp10.LAMR, avp10.HH = BASE["lam"], BASE["hh"]
    return pd.DataFrame(rows)


def st(x):
    x = pd.Series(x).dropna()
    if len(x) < 10: return None
    return dict(n=len(x), win=(x > 0).mean(), R=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12), tot=x.sum())


def cell(d): return f"{d['n']:4d} {d['win']:4.0%} {d['R']:+.3f}R (t{d['t']:+4.1f}) {d['tot']:+6.1f}R" if d else f"{'-':>33}"


def two(T, col="R"):
    return cell(st(T[col])), cell(st(T[T.year >= 2025][col]) if len(T) else None)


if __name__ == "__main__":
    S = E2.load("NQ"); yr = np.array([s["d"].year for s in S])
    say(f"AVP PIERCE PROOF - NQ {S[0]['d']:%Y-%m-%d} .. {S[-1]['d']:%Y-%m-%d}. Book v1. Cells: n, win, avg R (t), total R.")
    B = book(S, BASE); base_R = B.R.mean()

    say("\n## P0 reproduce avp_engine2 v1")
    T2 = E2.book(E2.trades(S, E2.WINS, ("all",)), [("all", "10:00"), ("all", "11-13")])
    ok0 = len(T2) == len(B) and np.allclose(np.sort(T2["R0.5"].values), np.sort(B.R.values), atol=1e-9)
    say(f"engine2 {len(T2)} trades avg {T2['R0.5'].mean():+.3f}R | this file {len(B)} trades avg {base_R:+.3f}R -> {'OK' if ok0 else 'MISMATCH - stop, results below are not trustworthy'}")

    say("\n## P1 why ~0 before 2023 (information years 2011-22 vs 2023-26)")
    A = book(S, BASE, years=(2000, 2100))
    say(f"{'year':>4} | {'net (cost 0.5)':^33} | {'gross (no cost)':^33} | stop pts | cost/stop | rel S  | 10:00 volume")
    for y, g in A.groupby("year"):
        say(f"{y:4d} | {cell(st(g.R)):33} | {cell(st(g.G)):33} | {g.sl.median():8.1f} | {0.5 / g.sl.median():9.1%} | {g.rel.median():.4f} | {g.vol.median():12,.0f}")
    old, new = A[A.year <= 2022], A[A.year >= 2023]
    so, sg = st(old.R), st(old.G)
    cost_ok = bool(sg and so and sg["n"] >= 100 and sg["R"] >= 0.10 and sg["t"] >= 1.5 and so["R"] < 0.10)
    q1, q3 = new.rel.quantile([0.25, 0.75]); sim_days = old[(old.rel >= q1) & (old.rel <= q3)]; sr = st(sim_days.R)
    reg_ok = bool(sr and sr["n"] >= 30 and sr["R"] >= 0.10 and sr["t"] >= 1.5)
    say(f"2011-22 net   : {cell(so)}")
    say(f"2011-22 gross : {cell(sg)}   -> cost explanation {'HOLDS' if cost_ok else 'does not hold'}")
    say(f"2011-22 days with relative S inside 2023-26 middle 50% ({q1:.4f}-{q3:.4f}): {cell(sr)}   -> regime explanation {'HOLDS' if reg_ok else 'does not hold'}")
    P1 = cost_ok or reg_ok
    say(f"P1 {'PASS' if P1 else 'FAIL'}")

    say("\n## P2 execution (2023-26 | 2025-26)")
    say(f"{'through':>7} {'slip':>4} {'cost':>4} | {'2023-26':^33} | {'2025-26':^33}")
    P2v = None
    for th in (0, 1, 2, 4):
        for sp in (0, 1, 2):
            for cs in (0.5, 1.0):
                p = dict(BASE, through=th * TICK, slip=sp * TICK, cost=cs); T = book(S, p); a, b = two(T)
                mark = "  <- realistic" if (th, sp, cs) == (1, 1, 0.5) else ""
                if (th, sp, cs) == (1, 1, 0.5): P2v = T.R.mean()
                say(f"{th:5d}tk {sp:2d}tk {cs:4.1f} | {a:33} | {b:33}{mark}")
    P2 = P2v is not None and P2v >= 0.10
    say(f"realistic avg R {P2v:+.3f} (needs >= +0.10) -> P2 {'PASS' if P2 else 'FAIL'}")

    say(f"\n## P3 robustness, one parameter at a time +-20% (base 2023-26 avg {base_R:+.3f}R; fail if <= 0 or < {base_R / 2:+.3f}R)")
    say(f"{'parameter':22} | {'2023-26':^33} | {'2025-26':^33}")
    say(f"{'base':22} | {two(B)[0]:33} | {two(B)[1]:33}")
    worst = None; P3 = True
    for key in ("stop", "tgt", "lam", "hh", "wscale", "pierce", "hold"):
        for f in (0.8, 1.2):
            v = BASE[key] * f; v = int(round(v)) if key in ("pierce", "hold") else v
            T = book(S, dict(BASE, **{key: v})); r = T.R.mean() if len(T) else -9; a, b = two(T)
            bad = r <= 0 or r < base_R / 2; P3 &= not bad
            if worst is None or r < worst[1]: worst = (f"{key} x{f}", r)
            say(f"{key + ' x' + str(f):22} | {a:33} | {b:33}{'  <- COLLAPSE' if bad else ''}")
    say(f"weakest: {worst[0]} {worst[1]:+.3f}R -> P3 {'PASS' if P3 else 'FAIL'}")

    say("\n######## VERDICT (criteria fixed before the run)")
    say(f"P0 reproduce   {'OK' if ok0 else 'MISMATCH'}")
    say(f"P1 why pre-2023 {'PASS' if P1 else 'FAIL'}")
    say(f"P2 execution    {'PASS' if P2 else 'FAIL'}")
    say(f"P3 robustness   {'PASS' if P3 else 'FAIL'}")
    say("ALL PASS -> paper-trade v1 (Pine) until 60 trades; fail if avg <= 0 or -15R." if (ok0 and P1 and P2 and P3) else
        "NOT PROVEN -> do not scale; read the failing part before changing anything.")
    open(os.path.join(H, "avp_proof_results.txt"), "w").write("\n".join(OUT) + "\n")
