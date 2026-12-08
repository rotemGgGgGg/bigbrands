"""Round 5 - 15:00 VWAP stretch on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 5'.
    python loop\r5_vwap15.py [--check]   -> loop\r5_vwap15_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0 = 930; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, k, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []; t0, flat = (1139, 1194) if control else (1259, 1314)
    for s in S:
        if s["d"].year < 2012: continue
        h, l, c = s["h"], s["l"], s["c"]; v = s["v"][R0:t0 + 1].astype(float)
        if v.sum() <= 0: v = np.ones_like(v)
        tp = (h[R0:t0 + 1].astype(float) + l[R0:t0 + 1] + c[R0:t0 + 1]) / 3
        vw = (tp * v).sum() / v.sum(); sg = np.sqrt((v * (tp - vw) ** 2).sum() / v.sum())
        if sg <= 0: continue
        z = (float(c[t0]) - vw) / sg
        if abs(z) <= k: continue
        side = -1 if z > 0 else 1; m = t0 + late; e = float(c[m])
        if (vw - e) * side <= 0: continue
        x = None
        for j in range(m + 1, flat + 1):
            if (l[j] <= vw) if side == -1 else (h[j] >= vw): x = vw; break
        if x is None: x = float(c[flat])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, vw, sg, z, e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 1.5, detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (k = 1.5)")
        for r in T[:8]: say(f"  {r[0].date()} side {r[3]:+d} VWAP {r[4]:.2f} sigma {r[5]:.2f} z {r[6]:+.2f} entry {r[7]:.2f} exit {r[8]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for k in (1.0, 1.5, 2.0):
        a = stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"15:00 VWAP stretch NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 5: {v}")
    open(os.path.join(H, "r5_vwap15_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
