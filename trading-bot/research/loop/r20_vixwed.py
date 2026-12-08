"""Round 20 - VIX settlement Wednesday: 09:30 -> 10:30 against the overnight move (NQ, sister ES).
    python loop\r20_vixwed.py [--check]   -> loop\r20_vixwed_results.txt
"""
import os, sys, datetime as dt, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, X1030 = 930, 989; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def vix_wed(y, m):
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    d = dt.date(ny, nm, 1); d += dt.timedelta((4 - d.weekday()) % 7); return d + dt.timedelta(14) - dt.timedelta(30)


VIXD = {vix_wed(y, m) for y in range(2011, 2028) for m in range(1, 13)}


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []
    for s in S:
        d = s["d"].date()
        if d.year < 2012 or d.weekday() != 2 or ((d in VIXD) == control): continue
        on = float(s["o"][R0]) - float(s["o"][0]); side = -int(np.sign(on))
        if side == 0: continue
        e = float(s["o"][R0 + late]); x = float(s["c"][X1030])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((side, on, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        say("VIX Wednesdays 2024: " + ", ".join(str(vix_wed(2024, m)) for m in range(1, 13)))
        T = [r for r in trades("NQ", detail=True) if r[0].year == 2024]
        say(f"check: {len(T)} trades in 2024")
        for r in T[:4]: say(f"  {r[0].date()} overnight {r[4]:+.2f} side {r[3]:+d} entry {r[5]:.2f} exit {r[6]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("VIX settlement Wednesday NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 20: {v}")
    open(os.path.join(H, "r20_vixwed_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
