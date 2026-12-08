"""Round 19 - quarterly index close (3rd Friday of Mar/Jun/Sep/Dec): go with the day 15:30 -> 15:59 (NQ, sister ES).
    python loop\r19_qclose.py [--check]   -> loop\r19_qclose_results.txt
"""
import os, sys, datetime as dt, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, T1530, CL = 930, 1289, 1319; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def third_friday(y, m):
    d = dt.date(y, m, 1); d += dt.timedelta((4 - d.weekday()) % 7); return d + dt.timedelta(14)


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []; idx = {s["d"].date(): s for s in S}
    for y in range(2012, 2027):
        for m in range(1, 13):
            if (m in (3, 6, 9, 12)) == control: continue
            s = idx.get(third_friday(y, m))
            if s is None: continue
            mv = float(s["c"][T1530]) - float(s["o"][R0]); side = int(np.sign(mv))
            if side == 0: continue
            e = float(s["c"][T1530 + late]); x = float(s["c"][CL])
            out.append((s["d"], side * (x - e) / e, cost / e) + ((side, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        for ctl in (False, True):
            T = [r for r in trades("NQ", control=ctl, detail=True) if r[0].year == 2012]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2012")
            for r in T[:4]: say(f"  {r[0].date()} {r[0].day_name()[:3]} side {r[3]:+d} entry {r[4]:.2f} exit {r[5]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("quarterly index close NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 19: {v}")
    open(os.path.join(H, "r19_qclose_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
