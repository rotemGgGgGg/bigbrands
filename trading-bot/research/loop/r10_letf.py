"""Round 10 - leveraged-ETF close flow on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 10'.
    python loop\r10_letf.py [--check]   -> loop\r10_letf_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, T1530, T1559 = 930, 1289, 1319; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, k, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    mv = np.array([float(s["c"][T1530]) / float(s["o"][R0]) - 1 for s in S])
    for i in range(20, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        sd = mv[i - 20:i].std(ddof=1)
        if sd <= 0: continue
        z = mv[i] / sd
        if (abs(z) < 0.5) if control else (abs(z) > k):
            side = 1 if mv[i] > 0 else -1; e = float(s["c"][T1530 + late]); x = float(s["c"][T1559])
            if side == 0: continue
            out.append((s["d"], side * (x - e) / e, cost / e) + ((z, e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 1.5, detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (k 1.5)")
        for r in T[:6]: say(f"  {r[0].date()} z {r[3]:+.2f} entry {r[4]:.2f} exit {r[5]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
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
    v = B.run(f"LETF close flow NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 10: {v}")
    open(os.path.join(H, "r10_letf_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
