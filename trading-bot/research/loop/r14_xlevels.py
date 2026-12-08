"""Round 14 - ES AVP ladder touched -> fade on NQ (sister: NQ ladder -> ES). Pre-registration: loop/RESULTS.md '## Round 14'.
    python loop\r14_xlevels.py [--check]   -> loop\r14_xlevels_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, END, FLAT = 930, 1290, 1314; LAMR, HH = 0.59 / 1.10, 0.10; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = {s["d"]: s for s in dfr_zones.load()}
    return _S[sym]


def ladder(s, rng=None):
    S = float(s["Sx"]) * LAMR; M = float(s["M"]); h_ = HH * S
    Z = [(M + k * S - h_, M + k * S + h_) for k in (1, 2, 3)] + [(M - k * S - h_, M - k * S + h_) for k in (1, 2, 3)]
    if rng is not None: Z = [(a + d, b + d) for (a, b), d in zip(Z, rng.choice([-0.5, 0.5], 6) * S)]
    return Z, S


def trades(lev, trd, X, cost_mult=1.0, late=0, control=False, detail=False):
    L, T = load(lev), load(trd); cost = COSTS[trd] * cost_mult; out = []; rng = np.random.default_rng(9)
    for d in sorted(set(L) & set(T)):
        if d.year < 2012: continue
        a_, t_ = L[d], T[d]; Z, _ = ladder(a_, rng if control else None); op = float(a_["o"][R0])
        h, l = a_["h"][R0:END + 1], a_["l"][R0:END + 1]; ev = None
        for lo, hi in Z:
            if lo <= op <= hi: continue
            x = np.flatnonzero((h >= lo) & (l <= hi))
            if len(x) and (ev is None or x[0] < ev[0]): ev = (int(x[0]), -1 if op < lo else 1)
        if ev is None: continue
        m = R0 + ev[0] + late; side = ev[1]; _, St = ladder(t_); c, hh, ll = t_["c"], t_["h"], t_["l"]
        e = float(c[m]); dist = X * St
        if dist < 0.001 * e: continue
        st, tp = e - side * dist, e + side * 1.5 * dist; x = None
        for j in range(m + 1, FLAT + 1):
            if (ll[j] <= st) if side == 1 else (hh[j] >= st): x = st - side * TICK; break
            if (hh[j] >= tp) if side == 1 else (ll[j] <= tp): x = tp; break
        if x is None: x = float(c[FLAT])
        out.append((d, side * (x - e) / e, cost / e) + ((side, m, e, st, tp, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    N, E = load("NQ"), load("ES")
    say(f"NQ {min(N).date()} .. {max(N).date()} ({len(N)}) | ES {min(E).date()} .. {max(E).date()} ({len(E)}) | common {len(set(N) & set(E))}")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("ES", "NQ", 1.0, detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (ES levels -> NQ, X 1.0)")
        for r in T[:6]: say(f"  {r[0].date()} {hm(r[4])} side {r[3]:+d} NQ entry {r[5]:.2f} stop {r[6]:.2f} target {r[7]:.2f} exit {r[8]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for X in (0.6, 1.0):
        a = stat(trades("ES", "NQ", X), 2012, 2019); grid.append((X, a))
        say(f"  X {X}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    X, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: X {X} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("ES", "NQ", X, cost_mult, late, control) if data == "main" else trades("NQ", "ES", X, cost_mult, late, control)
    v = B.run(f"ES ladder -> NQ fade (X {X}; sister NQ ladder -> ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 14: {v}")
    open(os.path.join(H, "r14_xlevels_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
