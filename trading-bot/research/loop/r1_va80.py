"""Round 1 - Market Profile 80 % rule on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 1'.
    python loop\r1_va80.py [--check]   -> loop\r1_va80_results.txt
"""
import os, sys, itertools, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, R1, FLAT = 930, 1320, 1314; _S, _VA = {}, {}
VARS = list(itertools.product((0.68, 0.70), (1, 2), ("edge", "eod")))


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def value_area(s, pct):
    h, l, c = (s[k][R0:R1].astype(float) for k in "hlc"); v = s["v"][R0:R1].astype(float)
    if v.sum() <= 0: v = np.ones_like(v)
    tp = (h + l + c) / 3; bw = tp.mean() * 0.00025; lo0 = tp.min()
    prof = np.bincount(np.floor((tp - lo0) / bw).astype(int), weights=v); poc = int(prof.argmax()); lo = hi = poc; tot = prof[poc]; need = pct * prof.sum()
    while tot < need:
        up = prof[hi + 1] if hi + 1 < len(prof) else -1.0; dn = prof[lo - 1] if lo > 0 else -1.0
        if up < 0 and dn < 0: break
        if up >= dn: hi += 1; tot += up
        else: lo -= 1; tot += dn
    return lo0 + lo * bw, lo0 + (hi + 1) * bw


def va(sym, i, pct):
    k = (sym, i, pct)
    if k not in _VA: _VA[k] = value_area(load(sym)[i], pct)
    return _VA[k]


def trades(sym, pct, n, ex, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]
        if s["d"].year < 2012 or (s["d"] - y["d"]).days > 4: continue
        val, vah = va(sym, i - 1, pct); o, h, l, c = s["o"], s["h"], s["l"], s["c"]; op = float(o[R0])
        if val <= op <= vah: continue
        side = -1 if op > vah else 1; run = 0; m = None
        for j in range(6):
            k = R0 + 29 + 30 * j; run = run + 1 if val <= c[k] <= vah else 0
            if run >= n: m = k; break
        if (m is None) != control: continue
        if control: m = R0 + 29 + 150
        m += late; e = float(c[m])
        st = (float(h[R0:m + 1].max()) + TICK) if side == -1 else (float(l[R0:m + 1].min()) - TICK)
        if abs(st - e) < 0.001 * e: continue
        tp = (val if side == -1 else vah) if ex == "edge" else None
        if tp is not None and (e - tp) * side >= 0: continue                 # already past the far edge
        x = None
        for j in range(m + 1, FLAT + 1):
            if (h[j] >= st) if side == -1 else (l[j] <= st): x = st - side * TICK; break
            if tp is not None and ((l[j] <= tp) if side == -1 else (h[j] >= tp)): x = tp; break
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, op, val, vah, m, e, st, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 0.70, 2, "edge", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (VA 70 %, N 2, edge)")
        for r in T[:8]: say(f"  {r[0].date()} side {r[3]:+d} open {r[4]:.2f} VA {r[5]:.2f}-{r[6]:.2f} entry min {r[7]} @ {r[8]:.2f} stop {r[9]:.2f} exit {r[10]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        out = sum(1 for i in range(1, len(S)) if S[i]['d'].year == 2012 and not (va('NQ', i - 1, 0.70)[0] <= S[i]['o'][R0] <= va('NQ', i - 1, 0.70)[1]))
        w = [100 * (va("NQ", i, 0.70)[1] - va("NQ", i, 0.70)[0]) / (S[i]["h"][R0:R1].max() - S[i]["l"][R0:R1].min()) for i in range(250)]
        say(f"  2012 days opening outside the value area: {out} | value area = {np.mean(w):.0f} % of the RTH range on average"); sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for pct, n, ex in VARS:
        a = stat(trades("NQ", pct, n, ex), 2012, 2019); grid.append(((pct, n, ex), a))
        say(f"  VA {pct:.0%} N {n} exit {ex:4}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    (pct, n, ex), a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: VA {pct:.0%}, N {n}, exit {ex} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", pct, n, ex, cost_mult, late, control)
    v = B.run(f"VA80 NQ (VA {pct:.0%}, N {n}, {ex}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 1: {v}")
    open(os.path.join(H, "r1_va80_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
