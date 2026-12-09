"""Round 56b - stress tests of the round 56 CANDIDATE (high-VXN Asia leg, long 18:00 -> 03:00). Pre-registration:
loop/RESULTS.md "Round 56b". These checks can only remove the rule; nothing here is chosen.
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python loop\\r56_deep.py      -> loop\\r56_deep_results.txt + loop\\r56_trades.csv
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
from r54_58 import pct
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
TICK, MNQ = 0.25, 2.0          # $ per NQ point on one MNQ


def trades(sym, thr=0.67, x_m=540, e_m=0, cost=None, stop=None, plain=False):
    """rows (date, net return, net pts, entry, exit, q). cost in points per round trip (default: the loop's cost)"""
    S = S1.load(sym); c_pts = S1.COSTS[sym] if cost is None else cost; out = []; rng = []
    for s in S:
        rng.append(float(s["h"][:540].max() - s["l"][:540].min()))
        if s["d"].year < 2012: continue
        q = pct(s["d"])
        if q is None or (not plain and q <= thr): continue
        e = float(s["o"][e_m]); x = float(s["o"][x_m]) if x_m < len(s["o"]) else float(s["c"][-1])
        if stop is not None and len(rng) > 20:
            sp = e - stop * np.mean(rng[-21:-1])
            hit = np.nonzero(s["l"][e_m:x_m] <= sp)[0]
            if len(hit): x = sp - TICK
        pts = x - e - c_pts; out.append((s["d"], pts / e, pts, e, x, q))
    return out


def st(rows, y0=2012, y1=2026):
    r = np.array([t[1] for t in rows if y0 <= t[0].year <= y1]); p = np.array([t[2] for t in rows if y0 <= t[0].year <= y1])
    if len(r) < 3: return dict(n=len(r), bp=np.nan, t=np.nan, pts=np.nan, win=np.nan)
    return dict(n=len(r), bp=1e4 * r.mean(), t=B._t(r), pts=p.mean(), win=100 * np.mean(r > 0))


def ln(nm, x): return f"  {nm:34} n {x['n']:5d} | avg {x['bp']:+6.1f} bp ({x['pts']:+6.2f} pts, ${MNQ * x['pts']:+7.2f}/MNQ) | win {x['win']:4.1f}% | t {x['t']:+5.2f}"


if __name__ == "__main__":
    S = S1.load("NQ")
    say(f"ROUND 56b - stress tests of: long NQ 18:00 -> 03:00 when VXN pct > 67 % (no stop, 1 pt) | NQ {S[0]['d'].date()} .. {S[-1]['d'].date()}\n")
    T = trades("NQ"); say("== THE RULE"); say(ln("2012-26", st(T))); say(ln("2020-26", st(T, 2020)))
    say(ln("plain Asia hold, every night", st(trades("NQ", plain=True)))); say(ln("ES (cost 0.5)", st(trades("ES"))))
    say("\n== YEAR BY YEAR (1 MNQ, after cost)")
    for y in sorted({t[0].year for t in T}):
        z = [t for t in T if t[0].year == y]; p = np.array([t[2] for t in z])
        say(f"  {y}: {len(z):3d} nights | net {p.sum():+8.1f} pts = ${MNQ * p.sum():+8.0f} | win {100 * np.mean(p > 0):4.1f}% | worst {p.min():+7.1f} pts")
    p = np.array([t[2] for t in T]); eq = np.cumsum(MNQ * p); dd = eq - np.maximum.accumulate(eq); k = int(np.argmin(dd))
    pk = int(np.argmax(eq[:k + 1])) if k > 0 else 0
    say(f"\n== RISK (1 MNQ)\n  total ${eq[-1]:+,.0f} over {len(p)} nights | max drawdown ${dd.min():,.0f} ({T[pk][0].date()} -> {T[k][0].date()})")
    say("  10 worst nights: " + " | ".join(f"{t[0].date()} {t[2]:+.0f} pts (VXN {100 * t[5]:.0f}%)" for t in sorted(T, key=lambda t: t[2])[:10]))
    say("\n== P1 THRESHOLD PLATEAU (2012-26 | 2020-26 t)"); p1 = []
    for th in (0.5, 0.6, 0.67, 0.75, 0.8, 0.9):
        a, b = st(trades("NQ", thr=th)), st(trades("NQ", thr=th), 2020); say(ln(f"VXN pct > {th:.0%}", a) + f" | 2020-26 t {b['t']:+.2f}")
        if th in (0.6, 0.67, 0.75, 0.8): p1.append(a)
    P1 = all(a["bp"] > 0 for a in p1) and sum(a["t"] >= 2 for a in p1) >= 3
    say("\n== P2 EXIT PLATEAU"); p2 = []
    for nm, m in (("00:00", 360), ("01:00", 420), ("02:00", 480), ("03:00", 540), ("04:00", 600), ("09:30", 930)):
        a = st(trades("NQ", x_m=m)); say(ln(f"exit {nm}", a))
        if nm in ("01:00", "02:00", "03:00", "04:00"): p2.append(a)
    P2 = all(a["bp"] > 0 for a in p2)
    say("\n== P3 EXECUTION (entry x cost per round trip)")
    for em, enm in ((0, "18:00"), (5, "18:05"), (15, "18:15")):
        say("  entry " + enm + ": " + " | ".join(f"cost {c:.1f} t {st(trades('NQ', e_m=em, cost=c))['t']:+.2f}" for c in (1.0, 2.0, 3.0)))
    a3 = st(trades("NQ", e_m=5, cost=2.0)); P3 = a3["t"] >= 2
    say("\n== P4 DISASTER STOP (1.5 x the 20-session average Asia range)")
    TS = trades("NQ", stop=1.5); a4 = st(TS); say(ln("with stop", a4)); P4 = a4["t"] >= 2.5
    say(f"  worst night with stop {min(t[2] for t in TS):+.0f} pts vs without {p.min():+.0f} pts")
    ok = lambda z: "PASS" if z else "fail"
    say(f"\nP1 threshold plateau {ok(P1)} | P2 exit plateau {ok(P2)} | P3 18:05 + 2 pts (t {a3['t']:+.2f}) {ok(P3)} | P4 disaster stop (t {a4['t']:+.2f}) {ok(P4)}")
    say("VERDICT round 56b: " + ("KEEP - goes to the book test and forward paper" if all((P1, P2, P3, P4)) else "DROP - a stress test failed"))
    with open(os.path.join(H, "r56_trades.csv"), "w", encoding="utf-8") as f:
        f.write("session_date,vxn_pct,entry_18_00,exit_03_00,net_pts,usd_per_MNQ\n")
        for t in T: f.write(f"{t[0].date()},{100 * t[5]:.1f},{t[3]:.2f},{t[4]:.2f},{t[2]:+.2f},{MNQ * t[2]:+.2f}\n")
    open(os.path.join(H, "r56_deep_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
