"""Round 2 - Initial Balance break on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 2'.
    python loop\r2_ib.py [--check]   -> loop\r2_ib_results.txt
"""
import os, sys, itertools, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, IB1, FLAT = 930, 990, 1314; _S = {}
WINS = {"10:30-12": (990, 1080), "12-14": (1080, 1200), "10:30-14": (990, 1200)}
VARS = list(itertools.product(WINS, (0.5, 1.0, None)))


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def first_break(h, l, hi, lo, a, b):
    """-> (minute, side) of the first minute in [a, b) trading 1 tick beyond the box; side 0 = both in one minute"""
    x = np.flatnonzero((h[a:b] >= hi + TICK) | (l[a:b] <= lo - TICK))
    if not len(x): return None, 0
    m = a + int(x[0]); up, dn = h[m] >= hi + TICK, l[m] <= lo - TICK
    return m, 0 if (up and dn) else (1 if up else -1)


def trades(sym, win, ext, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; a, b = WINS[win]; out = []
    for s in S:
        if s["d"].year < 2012: continue
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; hi, lo = float(h[R0:IB1].max()), float(l[R0:IB1].min()); ib = hi - lo; mid = (hi + lo) / 2
        m, side = first_break(h, l, hi, lo, IB1, 1200)
        if m is None or side == 0: continue
        if control:                                              # the later break of the OTHER edge
            x = np.flatnonzero((l[m + 1:1200] <= lo - TICK) if side == 1 else (h[m + 1:1200] >= hi + TICK))
            if not len(x): continue
            m = m + 1 + int(x[0]); side = -side
        if not (a <= m < b): continue
        lvl = hi + TICK if side == 1 else lo - TICK
        if ib / 2 < 0.001 * lvl: continue
        tp = (hi + ext * ib if side == 1 else lo - ext * ib) if ext is not None else None
        if late:
            m += 1; e = float(c[m])
            if (e - mid) * side <= 0 or (tp is not None and (e - tp) * side >= 0): continue
            x = None
        else:
            e = max(lvl, float(o[m])) if side == 1 else min(lvl, float(o[m]))
            x = (mid - side * TICK) if ((l[m] <= mid) if side == 1 else (h[m] >= mid)) else None
        j = m + 1
        while x is None and j <= FLAT:
            if (l[j] <= mid) if side == 1 else (h[j] >= mid): x = mid - side * TICK
            elif tp is not None and ((h[j] >= tp) if side == 1 else (l[j] <= tp)): x = tp
            j += 1
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, hi, lo, m, e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", "10:30-14", 0.5, control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012 (10:30-14, 1.5 x IB)")
            for r in T[:6]: say(f"  {r[0].date()} side {r[3]:+d} IB {r[5]:.2f}-{r[4]:.2f} break min {r[6]} ({r[6] // 60 - 6 if r[6] >= 360 else r[6] // 60 + 18}:{r[6] % 60:02d}) entry {r[7]:.2f} exit {r[8]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for win, ext in VARS:
        a = stat(trades("NQ", win, ext), 2012, 2019); grid.append(((win, ext), a))
        say(f"  break {win:8} exit {('%.1f x IB' % (1 + ext)) if ext else '15:55   '}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    (win, ext), a = max(ok, key=lambda g: g[1][2]); lab = ("%.1f x IB" % (1 + ext)) if ext else "15:55"
    say(f"CHOSEN: break {win}, exit {lab} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", win, ext, cost_mult, late, control)
    v = B.run(f"IB break NQ ({win}, exit {lab}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 2: {v}")
    open(os.path.join(H, "r2_ib_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
