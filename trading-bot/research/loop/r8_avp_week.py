"""Round 8 - weekly AVP ladder, first touch Mon-Wed, fade (NQ, sister ES). Pre-registration: loop/RESULTS.md '## Round 8'.
    python loop\r8_avp_week.py [--check]   -> loop\r8_avp_week_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, FLAT = 930, 1314; LAM, HH = 0.59, 0.10; _S, _W = {}, {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def weekly(sym):
    """-> {(iso year, iso week): (mu, S)} built from that week's sessions (18:00-16:00, volume-weighted)"""
    if sym in _W: return _W[sym]
    acc = {}
    for s in load(sym):
        k = tuple(s["d"].isocalendar()[:2]); tp = (s["h"][:1320].astype(float) + s["l"][:1320] + s["c"][:1320]) / 3
        v = s["v"][:1320].astype(float)
        if v.sum() <= 0: v = np.ones_like(v)
        acc.setdefault(k, []).append((tp, v))
    W = {}
    for k, L in acc.items():
        if len(L) < 4: continue
        tp = np.concatenate([a for a, _ in L]); v = np.concatenate([b for _, b in L]); mu = (tp * v).sum() / v.sum()
        W[k] = (mu, LAM * np.sqrt((v * (tp - mu) ** 2).sum() / v.sum()))
    _W[sym] = W; return W


def prev_week(d):
    p = d - np.timedelta64(7, "D") if False else d - __import__("pandas").Timedelta(days=7)
    return tuple(p.isocalendar()[:2])


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); W = weekly(sym); cost = COSTS[sym] * cost_mult; out = []; rng = np.random.default_rng(5); used = {}
    for s in S:
        d = s["d"]
        if d.year < 2012 or d.weekday() > 2: continue
        pw = prev_week(d)
        if pw not in W: continue
        mu, Sw = W[pw]; h_ = HH * Sw; wk = tuple(d.isocalendar()[:2])
        Z = {f"{sg}{k}": (mu + sg * k * Sw - h_, mu + sg * k * Sw + h_) for k in (1, 2, 3) for sg in (1, -1)}
        if control:
            sh = np.random.default_rng(abs(hash((sym, wk))) % 2**32).choice([-0.5, 0.5], 6) * Sw
            Z = {n: (a + x, b + x) for (n, (a, b)), x in zip(Z.items(), sh)}
        o, h, l, c = s["o"], s["h"], s["l"], s["c"]; op = float(o[R0]); ev = None
        for m in range(R0, 1290):
            for n, (a, b) in Z.items():
                if (wk, n) in used or a <= op <= b: continue
                if h[m] >= a and l[m] <= b: ev = (m, n, a, b); break
            if ev: break
        if ev is None: continue
        m, n, a, b = ev; used[(wk, n)] = 1
        side = -1 if op < a else 1; near = a if side == -1 else b
        if late: m += 1; e = float(c[m])
        else: e = near
        st = e - side * 0.4 * Sw; tp = e + side * 0.6 * Sw
        if 0.4 * Sw < 0.001 * e or (late and ((e - st) * side <= 0 or (tp - e) * side <= 0)): continue
        x = (st - side * TICK) if (not late and ((l[m] <= st) if side == 1 else (h[m] >= st))) else None
        j = m + 1
        while x is None and j <= FLAT:
            if (l[j] <= st) if side == 1 else (h[j] >= st): x = st - side * TICK
            elif (h[j] >= tp) if side == 1 else (l[j] <= tp): x = tp
            j += 1
        if x is None: x = float(c[FLAT])
        out.append((d, side * (x - e) / e, cost / e) + ((side, n, a, b, m, e, x, Sw) if detail else ()))
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 | weekly S median {100 * np.median([r[10] / r[8] for r in T]):.2f} % of price")
        for r in T[:8]: say(f"  {r[0].date()} {r[0].day_name()[:3]} zone {r[4]} {r[5]:.2f}-{r[6]:.2f} touch {hm(r[7])} side {r[3]:+d} entry {r[8]:.2f} exit {r[9]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant, nothing to choose): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("weekly AVP fade NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 8: {v}")
    open(os.path.join(H, "r8_avp_week_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
