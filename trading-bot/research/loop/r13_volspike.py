"""Round 13 - volume spike at an odd minute -> go with it (NQ, sister ES). Pre-registration: loop/RESULTS.md '## Round 13'.
    python loop\r13_volspike.py [--check]   -> loop\r13_volspike_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, R1 = 930, 1320; _S, _V = {}, {}
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
NEWS = {J(10, 0), J(10, 1), J(10, 30), J(14, 0), J(14, 1), J(14, 2)}
ODD = [m for m in range(J(10, 1), J(15, 31)) if m not in NEWS]


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
        _V[sym] = np.array([s["v"][R0:R1].astype(float) for s in _S[sym]])
    return _S[sym]


def trades(sym, hold, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); V = _V[sym]; cost = COSTS[sym] * cost_mult; out = []; mins = sorted(NEWS) if control else ODD
    idx = np.array(mins) - R0
    for i in range(20, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        avg = V[i - 20:i, idx].mean(axis=0); hit = np.flatnonzero((avg > 0) & (V[i, idx] > 5 * avg))
        if not len(hit): continue
        m = mins[hit[0]]; o, c = s["o"], s["c"]; side = int(np.sign(float(c[m]) - float(o[m])))
        if side == 0 or m + hold > 1319: continue
        e = float(c[m + late]); x = float(c[m + hold])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, m, V[i, m - R0] / avg[hit[0]], e, x) if detail else ()))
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
            T = [r for r in trades("NQ", 30, control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control (news) ' if ctl else ''}trades in 2012 (hold 30)")
            for r in T[:5]: say(f"  {r[0].date()} {hm(r[4])} x{r[5]:.1f} side {r[3]:+d} entry {r[6]:.2f} exit {r[7]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for hold in (30, 60):
        a = stat(trades("NQ", hold), 2012, 2019); grid.append((hold, a))
        say(f"  hold {hold}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    hold, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: hold {hold} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", hold, cost_mult, late, control)
    v = B.run(f"volume spike NQ (hold {hold}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 13: {v}")
    open(os.path.join(H, "r13_volspike_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
