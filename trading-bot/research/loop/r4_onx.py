"""Round 4 - overnight extreme fade on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 4'.
    python loop\r4_onx.py [--check]   -> loop\r4_onx_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0 = 930; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    a, b, flat = (1080, 1140, 1229) if control else (930, 990, 1079)
    for s in S:
        if s["d"].year < 2012: continue
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; hi, lo = float(h[:R0].max()), float(l[:R0].min()); R = hi - lo; mid = (hi + lo) / 2
        if R <= 0 or 0.25 * R < 0.001 * mid: continue
        x = np.flatnonzero((h[R0:b] >= hi + TICK) | (l[R0:b] <= lo - TICK))
        if not len(x): continue
        m = R0 + int(x[0])
        if m < a: continue                                        # control: no touch before 12:00
        up, dn = h[m] >= hi + TICK, l[m] <= lo - TICK
        if up and dn: continue
        side = -1 if up else 1; lvl = hi if up else lo; st = lvl - side * 0.25 * R
        if late:
            m += 1; e = float(c[m]); ex = None
            if (e - st) * side <= 0 or (mid - e) * side <= 0: continue
        else:
            e = lvl; ex = (st - side * TICK) if ((h[m] >= st) if side == -1 else (l[m] <= st)) else None
        j = m + 1
        while ex is None and j <= flat:
            if (h[j] >= st) if side == -1 else (l[j] <= st): ex = st - side * TICK
            elif (l[j] <= mid) if side == -1 else (h[j] >= mid): ex = mid
            j += 1
        if ex is None: ex = float(c[flat])
        out.append((s["d"], side * (ex - e) / e, cost / e) + ((side, hi, lo, m, e, st, ex) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012")
            for r in T[:6]: say(f"  {r[0].date()} side {r[3]:+d} ON {r[5]:.2f}-{r[4]:.2f} touch {r[6] // 60 - 6}:{r[6] % 60:02d} entry {r[7]:.2f} stop {r[8]:.2f} exit {r[9]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    a = stat(trades("NQ"), 2012, 2019)
    say(f"\n## 2012-19 (one variant, nothing to choose): n {a[0]} | avg {a[1]:+.1f} bp | t {a[2]:+.2f} | win {a[3]:.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("overnight extreme fade NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 4: {v}")
    open(os.path.join(H, "r4_onx_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
