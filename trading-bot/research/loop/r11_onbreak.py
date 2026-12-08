"""Round 11 - go with the overnight-extreme break (NQ, sister ES). Pre-registration: loop/RESULTS.md '## Round 11'.
    python loop\r11_onbreak.py [--check]   -> loop\r11_onbreak_results.txt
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
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; hi, lo = float(h[:R0].max()), float(l[:R0].min()); mid = (hi + lo) / 2
        x = np.flatnonzero((h[R0:b] >= hi + TICK) | (l[R0:b] <= lo - TICK))
        if not len(x): continue
        m = R0 + int(x[0])
        if m < a: continue
        up, dn = h[m] >= hi + TICK, l[m] <= lo - TICK
        if up and dn: continue
        side = 1 if up else -1; lvl = hi + TICK if up else lo - TICK; st = mid
        if late:
            m += 1; e = float(c[m]); ex = None
            if (e - st) * side <= 0: continue
        else:
            e = max(lvl, float(o[m])) if side == 1 else min(lvl, float(o[m]))
            ex = (st - side * TICK) if ((l[m] <= st) if side == 1 else (h[m] >= st)) else None
        if abs(e - st) < 0.001 * e: continue
        j = m + 1
        while ex is None and j <= flat:
            if (l[j] <= st) if side == 1 else (h[j] >= st): ex = st - side * TICK
            j += 1
        if ex is None: ex = float(c[flat])
        out.append((s["d"], side * (ex - e) / e, cost / e) + ((side, hi, lo, m, e, ex) if detail else ()))
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012")
            for r in T[:5]: say(f"  {r[0].date()} side {r[3]:+d} ON {r[5]:.2f}-{r[4]:.2f} break {hm(r[6])} entry {r[7]:.2f} exit {r[8]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("overnight break, go with it, NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 11: {v}")
    open(os.path.join(H, "r11_onbreak_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
