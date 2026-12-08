"""Round 7 - AVP acceptance on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 7'.
    python loop\r7_avp_accept.py [--check]   -> loop\r7_avp_accept_results.txt
"""
import os, sys, itertools, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, FLAT = 930, 1314; LAMR, EPS, HH = 0.59 / 1.10, 0.0011, 0.10; _S = {}
VARS = list(itertools.product(("L1-3", "L1-3+B"), (2, 3), (0.5, 1.0)))


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def zones(s, zset, rng=None):
    S = float(s["Sx"]) * LAMR; M = float(s["M"]); C = float(s["C"]); h = HH * S
    Z = [(M + k * S - h, M + k * S + h) for k in (1, 2, 3)] + [(M - k * S - h, M - k * S + h) for k in (1, 2, 3)]
    if zset == "L1-3+B": Z.append((C * (1 - EPS), C * (1 + EPS)))
    if rng is not None: Z = [(a + d, b + d) for (a, b), d in zip(Z, rng.choice([-0.5, 0.5], len(Z)) * S)]
    return sorted(Z), S


def trades(sym, zset, n, bb, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []; rng = np.random.default_rng(3) if control else None
    for s in S:
        if s["d"].year < 2012: continue
        Z, Sv = zones(s, zset, rng); o, h, l, c = s["o"], s["h"], s["l"], s["c"]; op = float(o[R0]); ev = None
        run = {}
        for k in range(R0 + 34, 1080, 5):                         # 5-min closes 10:05 .. 12:00 (index of the close minute)
            for zi, (a, b) in enumerate(Z):
                run[zi] = run.get(zi, 0) + 1 if a <= c[k] <= b else 0
                if run[zi] >= n and not (a <= op <= b): ev = (k, zi); break
            if ev: break
        if ev is None: continue
        k, zi = ev; a, b = Z[zi]; side = 1 if op < a else -1
        st = (a - bb * Sv) if side == 1 else (b + bb * Sv)
        nxt = [z for z in Z if (z[0] > b if side == 1 else z[1] < a)]
        tp = (min(z[0] for z in nxt) if side == 1 else max(z[1] for z in nxt)) if nxt else None
        m = k + late; e = float(c[m])
        if abs(e - st) < 0.001 * e or (e - st) * side <= 0 or (tp is not None and (tp - e) * side <= 0): continue
        x = None
        for j in range(m + 1, FLAT + 1):
            if (l[j] <= st) if side == 1 else (h[j] >= st): x = st - side * TICK; break
            if tp is not None and ((h[j] >= tp) if side == 1 else (l[j] <= tp)): x = tp; break
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, a, b, k, e, st, tp, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", "L1-3", 3, 0.5, detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (L1-3, N 3, B 0.5)")
        for r in T[:8]: say(f"  {r[0].date()} side {r[3]:+d} zone {r[4]:.2f}-{r[5]:.2f} accepted {hm(r[6] + 1)} entry {r[7]:.2f} stop {r[8]:.2f} target {r[9] if r[9] is None else round(r[9], 2)} exit {r[10]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for v in VARS:
        a = stat(trades("NQ", *v), 2012, 2019); grid.append((v, a))
        say(f"  zones {v[0]:7} N {v[1]} B {v[2]}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    v, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: zones {v[0]}, N {v[1]}, B {v[2]} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", *v, cost_mult, late, control)
    r = B.run(f"AVP acceptance NQ ({v[0]}, N {v[1]}, B {v[2]}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 7: {r}")
    open(os.path.join(H, "r7_avp_accept_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
