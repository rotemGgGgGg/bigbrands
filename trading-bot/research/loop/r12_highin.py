"""Round 12 - "the high is in": a first-hour extreme that holds 90 minutes -> trade against it (NQ, sister ES).
    python loop\r12_highin.py [--check]   -> loop\r12_highin_results.txt
"""
import os, sys, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; TICK = 0.25; R0, IB1, FLAT, WAIT = 930, 990, 1314, 90; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    for s in S:
        if s["d"].year < 2012: continue
        h, l, c = s["h"], s["l"], s["c"]
        mH = R0 + int(np.argmax(h[R0:IB1])); Hx = float(h[mH]); mL = R0 + int(np.argmin(l[R0:IB1])); Lx = float(l[mL])
        cand = []
        for side, m0, lvl in ((-1, mH, Hx), (1, mL, Lx)):
            seg = h[m0 + 1:m0 + WAIT + 1] if side == -1 else l[m0 + 1:m0 + WAIT + 1]
            held = not np.any(seg >= lvl + TICK) if side == -1 else not np.any(seg <= lvl - TICK)
            if held != control: cand.append((m0 + WAIT, side, lvl))
        if not cand: continue
        m, side, lvl = min(cand)
        if control: lvl = float(h[R0:m + 1].max()) if side == -1 else float(l[R0:m + 1].min())
        st = lvl - side * TICK; m += late; e = float(c[m])
        if (e - st) * side <= 0 or abs(e - st) < 0.001 * e: continue
        x = None
        for j in range(m + 1, FLAT + 1):
            if (l[j] <= st) if side == 1 else (h[j] >= st): x = st - side * TICK; break
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, lvl, m, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    hm = lambda m: f"{m // 60 - 6}:{m % 60:02d}"
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012")
            for r in T[:5]: say(f"  {r[0].date()} side {r[3]:+d} extreme {r[4]:.2f} entry {hm(r[5])} @ {r[6]:.2f} exit {r[7]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("the high is in, NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 12: {v}")
    open(os.path.join(H, "r12_highin_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
