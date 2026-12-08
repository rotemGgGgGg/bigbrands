"""Round 17 - month-end rebalancing: trade against a large month-to-date move in the last 3 days (NQ, sister ES).
    python loop\r17_meRebal.py [--check]   -> loop\r17_meRebal_results.txt
"""
import os, sys, itertools, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; CL = 1319; _S = {}
VARS = list(itertools.product((1.0, 1.5), ("all", "quarter")))


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, k, which, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []; mo = [s["d"].month for s in S]
    cl = np.array([float(s["c"][CL]) for s in S]); r = np.diff(np.log(cl), prepend=np.nan)
    ends = [i for i in range(len(S) - 1) if mo[i] != mo[i + 1]]
    for p, i in zip(ends[:-1], ends[1:]):                                 # p = previous month end, i = this month end
        if S[i]["d"].year < 2012 or (which == "quarter" and mo[i] not in (3, 6, 9, 12)): continue
        a = i - 3; days = a - p
        if days < 5 or a - 20 < 1: continue
        sg = np.std(r[a - 19:a + 1], ddof=1); z = (cl[a] / cl[p] - 1) / (sg * np.sqrt(days))
        if (abs(z) < 0.5) if control else (abs(z) > k):
            side = -1 if z > 0 else 1; e = float(S[a]["c"][CL + late]); x = float(S[i]["c"][CL + late])
            out.append((S[i]["d"], side * (x - e) / e, cost / e) + ((z, S[a]["d"], e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 1.0, "all", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (k 1, all)")
        for r in T: say(f"  z {r[3]:+.2f} in {r[4].date()} @ {r[5]:.2f} -> out {r[0].date()} @ {r[6]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t; at most 96 months, so no n >= 100 filter)")
    grid = []
    for v in VARS:
        a = stat(trades("NQ", *v), 2012, 2019); grid.append((v, a))
        say(f"  k {v[0]} {v[1]:7}: n {a[0]:3d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    v, a = max(grid, key=lambda g: g[1][2])
    say(f"CHOSEN: k {v[0]}, {v[1]} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", *v, cost_mult, late, control)
    r = B.run(f"month-end rebalancing NQ (k {v[0]}, {v[1]}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 17: {r}")
    open(os.path.join(H, "r17_meRebal_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
