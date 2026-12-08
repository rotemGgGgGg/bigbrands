"""Round 3 - naked POC magnet on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 3'.
    python loop\r3_poc.py [--check]   -> loop\r3_poc_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, R1, ENT, OUTM = 930, 1320, 959, 1079; _S, _P = {}, {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def poc(sym, i):
    if (sym, i) not in _P:
        s = load(sym)[i]; h, l, c = (s[k][R0:R1].astype(float) for k in "hlc"); v = s["v"][R0:R1].astype(float)
        if v.sum() <= 0: v = np.ones_like(v)
        tp = (h + l + c) / 3; bw = tp.mean() * 0.00025; lo0 = tp.min()
        prof = np.bincount(np.floor((tp - lo0) / bw).astype(int), weights=v); _P[(sym, i)] = lo0 + (int(prof.argmax()) + 0.5) * bw
    return _P[(sym, i)]


def trades(sym, k, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    for i in range(k, len(S)):
        s = S[i]
        if s["d"].year < 2012 or any((S[j]["d"] - S[j - 1]["d"]).days > 4 for j in range(i - k + 1, i + 1)): continue
        p = poc(sym, i - k); b = S[i - k]
        lo = min([float(b["l"][R1:].min())] + [float(S[j]["l"].min()) for j in range(i - k + 1, i)] + [float(s["l"][:ENT + 1].min())])
        hi = max([float(b["h"][R1:].max())] + [float(S[j]["h"].max()) for j in range(i - k + 1, i)] + [float(s["h"][:ENT + 1].max())])
        touched = lo <= p <= hi
        if touched != control: continue
        h, l, c = s["h"], s["l"], s["c"]; m = ENT + late; e = float(c[m]); ref = float(c[ENT]); dist = abs(p - ref)
        if dist < 0.001 * ref: continue
        side = 1 if p > ref else -1; st = ref - side * dist
        if (p - e) * side <= 0 or (e - st) * side <= 0: continue
        x = None
        for j in range(m + 1, OUTM + 1):
            if (l[j] <= st) if side == 1 else (h[j] >= st): x = st - side * TICK; break
            if (h[j] >= p) if side == 1 else (l[j] <= p): x = p; break
        if x is None: x = float(c[OUTM])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, p, e, st, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", 1, control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control (touched) ' if ctl else 'naked '}trades in 2012 (k = 1)")
            for r in T[:6]: say(f"  {r[0].date()} side {r[3]:+d} POC {r[4]:.2f} entry {r[5]:.2f} stop {r[6]:.2f} exit {r[7]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for k in (1, 2, 3):
        a = stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  POC {k} day(s) back: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: POC {k} day(s) back (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"naked POC NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 3: {v}")
    open(os.path.join(H, "r3_poc_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
