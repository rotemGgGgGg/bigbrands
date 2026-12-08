"""Round 6 - balance (time at price) break on NQ (sister ES). Pre-registration: loop/RESULTS.md '## Round 6'.
    python loop\r6_balance.py [--check]   -> loop\r6_balance_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, R1, FLAT = 930, 1320, 1314; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    rng = [float(s["h"][R0:R1].max() - s["l"][R0:R1].min()) for s in S]
    for i in range(20, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        h, l, c = s["h"], s["l"], s["c"]; lim = 0.3 * np.mean(rng[i - 20:i]); box = None
        for t in range(1050, 1231, 5):                           # 11:30 .. 14:30 = minute index of the mark
            hi, lo = float(h[t - 60:t].max()), float(l[t - 60:t].min())
            if hi - lo < lim: box = (t, hi, lo); break
        if box is None: continue
        t, hi, lo = box
        if hi - lo < 0.001 * hi: continue
        m = side = None
        for k in range(t + 4, 1290, 5):                          # 5-min closes after the box, up to 15:30
            if c[k] > hi: m, side = k, 1; break
            if c[k] < lo: m, side = k, -1; break
        if m is None: continue
        st = lo if side == 1 else hi; m += late; e = float(c[m])
        if control: side = -side; st = e - side * abs(e - st)
        if (e - st) * side <= 0: continue
        x = None
        for j in range(m + 1, FLAT + 1):
            if (l[j] <= st) if side == 1 else (h[j] >= st): x = st - side * TICK; break
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, t, hi, lo, m, e, x) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012")
        for r in T[:8]: say(f"  {r[0].date()} box to {hm(r[4])} {r[6]:.2f}-{r[5]:.2f} break close {hm(r[7] + 1)} side {r[3]:+d} entry {r[8]:.2f} exit {r[9]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    a = stat(trades("NQ"), 2012, 2019)
    say(f"\n## 2012-19 (one variant, nothing to choose): n {a[0]} | avg {a[1]:+.1f} bp | t {a[2]:+.2f} | win {a[3]:.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("balance break NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 6: {v}")
    open(os.path.join(H, "r6_balance_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
