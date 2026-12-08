"""Round 9 - AVP zone first touch on a bar ending at :00 / :30, fade (NQ, sister ES). Pre-registration: loop/RESULTS.md.
    python loop\r9_avp_clock.py [--check]   -> loop\r9_avp_clock_results.txt
"""
import os, sys, itertools, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, END, FLAT = 930, 1290, 1314; LAMR, EPS, HH = 0.59 / 1.10, 0.0011, 0.10
_S, _E = {}, {}
VARS = list(itertools.product((1, 5), (0.6, 1.0), (1.0, 1.5)))


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def first_touches(sym, i):
    """-> sorted list of (minute, side, near edge, S) - each zone's first RTH touch, open outside the zone"""
    if (sym, i) in _E: return _E[(sym, i)]
    s = load(sym)[i]; S = float(s["Sx"]) * LAMR; M = float(s["M"]); C = float(s["C"]); h_ = HH * S
    Z = [(M + k * S - h_, M + k * S + h_) for k in (1, 2, 3)] + [(M - k * S - h_, M - k * S + h_) for k in (1, 2, 3)] + [(C * (1 - EPS), C * (1 + EPS))]
    h, l = s["h"][R0:END + 1], s["l"][R0:END + 1]; op = float(s["o"][R0]); ev = []
    for a, b in Z:
        if a <= op <= b: continue
        x = np.flatnonzero((h >= a) & (l <= b))
        if len(x): ev.append((R0 + int(x[0]), -1 if op < a else 1, a if op < a else b, S))
    _E[(sym, i)] = sorted(ev); return _E[(sym, i)]


def on_clock(m, bar):
    mm = (m + 18 * 60) % 60                                         # minute-of-hour of the 1-min bar's start
    return mm in ((59, 29) if bar == 1 else (55, 56, 57, 58, 59, 25, 26, 27, 28, 29))


def trades(sym, bar, X, R, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    for i, s in enumerate(S):
        if s["d"].year < 2012: continue
        ev = next((e for e in first_touches(sym, i) if on_clock(e[0], bar) != control), None)
        if ev is None: continue
        m, side, near, Sv = ev; o, h, l, c = s["o"], s["h"], s["l"], s["c"]
        e = float(c[m + 1]) if late else near; m += late
        st = e - side * X * Sv; tp = e + side * R * X * Sv
        if X * Sv < 0.001 * e: continue
        x = (st - side * TICK) if (not late and ((l[m] <= st) if side == 1 else (h[m] >= st))) else None
        j = m + 1
        while x is None and j <= FLAT:
            if (l[j] <= st) if side == 1 else (h[j] >= st): x = st - side * TICK
            elif (h[j] >= tp) if side == 1 else (l[j] <= tp): x = tp
            j += 1
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, m, e, st, tp, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", 5, 1.0, 1.0, control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012 (5-min bar, X 1.0, R 1)")
            for r in T[:5]: say(f"  {r[0].date()} touch {hm(r[4])} side {r[3]:+d} entry {r[5]:.2f} stop {r[6]:.2f} target {r[7]:.2f} exit {r[8]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for v in VARS:
        a = stat(trades("NQ", *v), 2012, 2019); grid.append((v, a))
        say(f"  bar {v[0]}m X {v[1]} R {v[2]}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    v, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: bar {v[0]}m, X {v[1]}, R {v[2]} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", *v, cost_mult, late, control)
    r = B.run(f"AVP x clock fade NQ (bar {v[0]}m, X {v[1]}, R {v[2]}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 9: {r}")
    open(os.path.join(H, "r9_avp_clock_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
