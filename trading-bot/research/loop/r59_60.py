"""Rounds 59-60 - bond-market information for NQ (sister ES). Pre-registration: loop/RESULTS.md "Rounds 59-60".
  59 pension rebalancing: last sessions of the month, against stocks-minus-bonds month to date
  60 risk-parity de-leveraging: next RTH short when 10-year yield volatility is in its top fifth / tenth
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research
    git pull
    python loop\\r59_60.py [--check]   -> loop\\r59_60_results.txt
Yields: FRED DGS10 (loop/fred/DGS10.csv, public). A session only uses yields dated BEFORE its own date.
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, X1555, C1559, SIG = 930, 1314, 1319, 1314
DUR = 8.0                                                    # 10-year note duration: bond return ~ -DUR x yield change

Y = pd.read_csv(os.path.join(H, "fred", "DGS10.csv"))
Y.columns = ["d", "y"]; Y["d"] = pd.to_datetime(Y.d); Y["y"] = pd.to_numeric(Y.y, errors="coerce")
Y = Y.dropna().set_index("d").y / 100.0
YI = Y.index.values; YV = Y.values; DY = np.diff(YV, prepend=np.nan)


def ybefore(d):
    """index of the last yield dated strictly before session date d (no same-day information)."""
    return int(np.searchsorted(YI, np.datetime64(pd.Timestamp(d).normalize()))) - 1


# ---------- round 59 ----------
def r59(sym, hold, cost_mult=1.0, late=0, control=False, detail=False):
    """Enter at the 15:59 close of session a = (month's last session - hold), exit at the last session's 15:59 close.
    spread = NQ month to date (previous month-end close -> a's 15:55) - bond month to date (-DUR x yield change).
    side = -sign(spread). control: the same trade placed 10 sessions earlier (mid-month), signal measured the same way."""
    S = S1.load(sym); cost = COSTS[sym] * cost_mult; out = []; mo = [s["d"].month for s in S]
    ends = [i for i in range(len(S) - 1) if mo[i] != mo[i + 1]]
    for p, i in zip(ends[:-1], ends[1:]):
        if control: i = i - 10
        a = i - hold
        if S[i]["d"].year < 2012 or a - p < 5: continue
        yp, ya = ybefore(S[p + 1]["d"]), ybefore(S[a]["d"])   # yield at the previous month end / the day before a
        if yp < 0 or ya < 0: continue
        eq = float(S[a]["c"][SIG]) / float(S[p]["c"][C1559]) - 1; bd = -DUR * (YV[ya] - YV[yp]); sp = eq - bd
        side = -int(np.sign(sp))
        if side == 0: continue
        e = float(S[a]["c"][C1559 + late]); x = float(S[i]["c"][C1559 + late])
        out.append((S[i]["d"], side * (x - e) / e, cost / e) + ((sp, eq, bd, S[a]["d"], e, x) if detail else ()))
    return out


# ---------- round 60 ----------
def bq(d):
    """percentile of the 20-day std of daily 10y yield changes (through the day before d) within its previous 252 values."""
    k = ybefore(d)
    if k < 300: return None
    v = pd.Series(DY[k - 300:k + 1]).rolling(20).std().values[-253:]
    return float((v[:-1] < v[-1]).mean())


def r60(sym, thr, cost_mult=1.0, late=0, control=False, detail=False):
    """SHORT 09:30 open -> 15:55 close on sessions whose bond-vol percentile (as of the day before) > thr.
    control: the same short on sessions with percentile < 0.5."""
    S = S1.load(sym); cost = COSTS[sym] * cost_mult; out = []
    for s in S:
        if s["d"].year < 2012: continue
        q = bq(s["d"])
        if q is None or ((q < 0.5) if control else (q <= thr)): continue
        e = float(s["o"][R0 + late]); x = float(s["c"][X1555 + late])
        out.append((s["d"], -(x - e) / e, cost / e) + ((q, e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c, *_ in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net) if len(net) > 2 else 0.0, 100 * np.mean(net > 0) if len(net) else 0.0)


def choose(rnd, fn, grid, label):
    say(f"\n=== ROUND {rnd} === choice on 2012-19 (highest t, n >= 30)")
    best = None
    for v in grid:
        a = stat(fn("NQ", v), 2012, 2019)
        say(f"  {label} {v}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
        if a[0] >= 30 and (best is None or a[2] > best[1][2]): best = (v, a)
    if best is None: say("no variant with n >= 30 -> DEAD"); return None
    say(f"CHOSEN: {label} {best[0]} (2012-19 t {best[1][2]:+.2f}, n {best[1][0]})"); return best[0]


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} | DGS10 {Y.index[0].date()} .. {Y.index[-1].date()}")
    if "--check" in sys.argv:
        for r in r59("NQ", 4, detail=True)[:4]:
            say(f"  59: in {r[6].date()} @ {r[7]:.2f} out {r[0].date()} @ {r[8]:.2f} | eq {1e2 * r[4]:+.2f}% bond {1e2 * r[5]:+.2f}% -> {1e4 * (r[1] - r[2]):+.1f} bp")
        T = r60("NQ", 0.8, detail=True); say(f"  60: {len(T)} sessions with bond-vol pct > 0.8")
        for r in T[:3]: say(f"     {r[0].date()} q {r[3]:.2f} {r[4]:.2f} -> {r[5]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    R = {}
    h = choose(59, lambda sym, v, **k: r59(sym, v, **k), (2, 4), "hold sessions")
    if h is not None:
        def m59(data="main", cost_mult=1.0, late=0, control=False):
            return [r[:3] for r in r59("NQ" if data == "main" else "ES", h, cost_mult, late, control)]
        R[59] = B.run(f"r59 pension rebalancing, hold {h} NQ (sister ES)", m59, sister=True, say=say)
    else: R[59] = "DEAD"
    say(f"VERDICT round 59: {R[59]}")
    q = choose(60, lambda sym, v, **k: r60(sym, v, **k), (0.8, 0.9), "bond-vol pct >")
    if q is not None:
        def m60(data="main", cost_mult=1.0, late=0, control=False):
            return [r[:3] for r in r60("NQ" if data == "main" else "ES", q, cost_mult, late, control)]
        R[60] = B.run(f"r60 short RTH on high bond vol (> {q}) NQ (sister ES)", m60, sister=True, say=say)
    else: R[60] = "DEAD"
    say(f"VERDICT round 60: {R[60]}")
    open(os.path.join(H, "r59_60_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
