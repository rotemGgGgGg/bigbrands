"""Round 16 - turn of the month, 5 fixed windows, long (NQ, sister ES). Pre-registration: loop/RESULTS.md '## Round 16'.
    python loop\r16_tom.py [--check]   -> loop\r16_tom_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; CL = 1319; _S = {}
WINS = {"A 0..+3": (0, 3), "B -3..+3": (-3, 3), "C 0..+1": (0, 1), "D +1..+3": (1, 3), "E -3..0": (-3, 0)}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, w, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; a, b = WINS[w]; out = []; mo = [s["d"].month for s in S]
    for i in range(len(S) - 1):
        if mo[i] == mo[i + 1]: continue                                   # i = day 0
        sh = -10 if control else 0; ia, ib = i + a - 1 + sh, i + b + sh
        if ia < 0 or ib >= len(S): continue
        if S[ib]["d"].year < 2012: continue
        e = float(S[ia]["c"][CL + late]); x = float(S[ib]["c"][CL + late])
        out.append((S[ib]["d"], (x - e) / e, cost / e) + ((S[ia]["d"], e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", "B -3..+3", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012 (window B)")
            for r in T[:4]: say(f"  in {r[3].date()} {r[3].day_name()[:3]} @ {r[4]:.2f} -> out {r[0].date()} {r[0].day_name()[:3]} @ {r[5]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t; 96 months, so no n >= 100 filter)")
    grid = []
    for w in WINS:
        a = stat(trades("NQ", w), 2012, 2019); grid.append((w, a))
        say(f"  {w:9}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    w, a = max(grid, key=lambda g: g[1][2])
    say(f"CHOSEN: window {w} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", w, cost_mult, late, control)
    v = B.run(f"turn of month NQ ({w}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 16: {v}")
    open(os.path.join(H, "r16_tom_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
