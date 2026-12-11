"""Rounds 63-64 - the VIX term structure (VIX / VIX3M) for NQ (sister ES). Pre-registration: loop/RESULTS.md "Rounds 63-64".
  63 long RTH while the curve is inverted   64 long the week after the curve turns back to normal
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python loop\\r63_64.py [--check]   -> loop\\r63_64_results.txt
Data: FRED VIXCLS and VXVCLS (loop/fred/). A session only uses closes dated BEFORE its own date.
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, X1555 = 930, 1314


def fred(n):
    f = pd.read_csv(os.path.join(H, "fred", n + ".csv")); f.columns = ["d", "v"]
    f["d"] = pd.to_datetime(f.d); f["v"] = pd.to_numeric(f.v, errors="coerce"); return f.dropna().set_index("d").v


TS = (fred("VIXCLS") / fred("VXVCLS")).dropna()                       # > 1 = inverted (short-dated protection dearer)
TI = TS.index.values; TV = TS.values


def kb(d):
    """index of the last ratio dated strictly before session date d."""
    return int(np.searchsorted(TI, np.datetime64(pd.Timestamp(d).normalize()))) - 1


def r63(sym, x, cost_mult=1.0, late=0, control=False, detail=False):
    """LONG 09:30 open -> 15:55 close when the ratio before the session > x. control: ratio < 0.85 (a calm, steep curve)."""
    S = S1.load(sym); cost = COSTS[sym] * cost_mult; out = []
    for s in S:
        if s["d"].year < 2012: continue
        k = kb(s["d"])
        if k < 0: continue
        r = TV[k]
        if (r >= 0.85) if control else (r <= x): continue
        e = float(s["o"][R0 + late]); xx = float(s["c"][X1555 + late])
        out.append((s["d"], (xx - e) / e, cost / e) + ((r, e, xx) if detail else ()))
    return out


def r64(sym, h, cost_mult=1.0, late=0, control=False, detail=False):
    """Event: the ratio closes below 1 after >= 3 closes in a row above 1 (the curve turns back to normal).
    LONG from the first session after it (09:30) for h sessions (chained inside each session; rolls never enter).
    control: the mirror event - the ratio closes above 1 after >= 3 closes in a row below 1 (the curve turns inverted)."""
    S = S1.load(sym); cost = COSTS[sym] * cost_mult; out = []; used = -1
    dd = np.array([np.datetime64(s["d"].normalize()) for s in S])
    for k in range(3, len(TV)):
        a, b = (TV[k - 3:k] > 1).all(), TV[k] < 1
        if control: a, b = (TV[k - 3:k] < 1).all(), TV[k] > 1
        if not (a and b): continue
        i = int(np.searchsorted(dd, TI[k], side="right"))                   # first session dated after the event close
        if i <= used or i + h > len(S) or S[i]["d"].year < 2012: continue
        if (dd[i] - TI[k]) > np.timedelta64(5, "D"): continue                # no session soon after the event (data gap)
        ss = S[i:i + h]; g = 1.0
        for j, s in enumerate(ss):
            p0 = float(s["o"][R0 + late]) if j == 0 else float(s["o"][0])
            p1 = float(s["c"][X1555 + late]) if j == len(ss) - 1 else float(s["c"][-1])
            g *= p1 / p0
        used = i + h - 1
        out.append((ss[-1]["d"], g - 1, cost / float(ss[0]["o"][R0 + late])) + ((pd.Timestamp(TI[k]), TV[k]) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c, *_ in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net) if len(net) > 2 else 0.0, 100 * np.mean(net > 0) if len(net) else 0.0)


def go(rnd, name, fn, grid, label):
    say(f"\n=== ROUND {rnd} === choice on 2012-19 (highest t, n >= 30)")
    best = None
    for v in grid:
        a = stat(fn("NQ", v), 2012, 2019)
        say(f"  {label} {v}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
        if a[0] >= 30 and (best is None or a[2] > best[1][2]): best = (v, a)
    if best is None: say("no variant with n >= 30 -> DEAD"); return "DEAD"
    v = best[0]; say(f"CHOSEN: {label} {v} (2012-19 t {best[1][2]:+.2f}, n {best[1][0]})")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return [r[:3] for r in fn("NQ" if data == "main" else "ES", v, cost_mult, late, control)]
    return B.run(f"r{rnd} {name} ({label} {v}) NQ (sister ES)", make, sister=True, say=say)


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} | VIX/VIX3M {TS.index[0].date()} .. {TS.index[-1].date()}")
    say(f"ratio > 1 on {100 * np.mean(TV[TS.index.year >= 2012] > 1):.1f}% of days since 2012")
    if "--check" in sys.argv:
        T = r63("NQ", 1.0, detail=True); say(f"  63: {len(T)} sessions with ratio > 1")
        for r in T[:3]: say(f"     {r[0].date()} ratio {r[3]:.3f} {r[4]:.2f} -> {r[5]:.2f} {1e4 * (r[1] - r[2]):+.1f} bp")
        for r in r64("NQ", 5, detail=True)[:4]: say(f"  64: event {r[3].date()} ratio {r[4]:.3f} -> out {r[0].date()} {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    R = {63: go(63, "long RTH while the VIX curve is inverted", r63, (0.95, 1.0), "ratio >")}
    say(f"VERDICT round 63: {R[63]}")
    R[64] = go(64, "long after the VIX curve turns back to normal", r64, (3, 5), "hold sessions")
    say(f"VERDICT round 64: {R[64]}")
    open(os.path.join(H, "r63_64_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
