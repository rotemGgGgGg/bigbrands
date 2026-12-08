"""Round 18 - quarterly roll week, with / against the 20-day trend (NQ, sister ES). Pre-registration: loop/RESULTS.md.
Hold = chained intra-session returns (the NQ.v.0 contract switch sits in the 17:00 -> 18:00 halt and is skipped).
    python loop\r18_rollweek.py [--check]   -> loop\r18_rollweek_results.txt
"""
import os, sys, datetime as dt, importlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import battery as B
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
COSTS = {"NQ": 1.0, "ES": 0.5}; R0, CL = 930, 1319; _S = {}


def load(sym):
    if sym not in _S:
        os.environ["EDGE_SYMBOL"] = sym
        import dfr_zones; importlib.reload(dfr_zones); _S[sym] = dfr_zones.load()
    return _S[sym]


def roll_thursday(y, m):
    d = dt.date(y, m, 1); d += dt.timedelta((4 - d.weekday()) % 7); third_fri = d + dt.timedelta(14)
    return third_fri - dt.timedelta(8)


def trades(sym, side_mode, cost_mult=1.0, late=0, control=False, detail=False):
    S = load(sym); cost = COSTS[sym] * cost_mult; out = []; idx = {s["d"].date(): i for i, s in enumerate(S)}
    dates = [s["d"].date() for s in S]
    for y in range(2012, 2027):
        for m in range(1, 13):
            if (m in (3, 6, 9, 12)) == control: continue
            th = roll_thursday(y, m); mon = th - dt.timedelta(3); fri = th + dt.timedelta(1)
            wk = [i for i in range(len(S)) if mon <= dates[i] <= fri] if False else [idx[d] for d in (mon + dt.timedelta(k) for k in range(5)) if d in idx]
            if len(wk) < 3 or wk[0] < 21: continue
            p = wk[0] - 1; trend = np.sign(float(S[p]["c"][CL]) - float(S[p - 20]["c"][CL]))
            if trend == 0: continue
            side = int(trend) if side_mode == "with" else -int(trend)
            g = 1.0; e = float(S[wk[0]]["o"][R0 + late])
            for k, i in enumerate(wk):
                a = float(S[i]["o"][R0 + late]) if k == 0 else float(S[i]["o"][0])
                b = float(S[i]["c"][CL + late]) if k == len(wk) - 1 else float(S[i]["c"][-1])
                g *= b / a
            out.append((S[wk[-1]]["d"], side * (g - 1), cost / e) + ((S[wk[0]]["d"], side, g) if detail else ()))
    return out


def stat(rows, y0, y1):
    net = np.array([g - c for d, g, c in rows if y0 <= d.year <= y1])
    return (len(net), 1e4 * net.mean() if len(net) else 0.0, B._t(net), 100 * np.mean(net > 0) if len(net) else 0.0)


if __name__ == "__main__":
    S = load("NQ"); E = load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        say("roll Thursdays 2016: " + ", ".join(str(roll_thursday(2016, m)) for m in (3, 6, 9, 12)) + "  (NQ_rolls.json switches: 2016-03-14, 06-13, 09-12, 12-13)")
        for ctl in (False, True):
            T = [r for r in trades("NQ", "with", control=ctl, detail=True) if r[0].year == 2016]
            say(f"check: {len(T)} {'control ' if ctl else ''}trades in 2016")
            for r in T[:4]: say(f"  {r[3].date()} -> {r[0].date()} side {r[4]:+d} gross {1e4 * (r[5] - 1):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t)")
    grid = []
    for sm in ("with", "against"):
        a = stat(trades("NQ", sm), 2012, 2019); grid.append((sm, a))
        say(f"  {sm:7}: n {a[0]:3d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    sm, a = max(grid, key=lambda g: g[1][2])
    say(f"CHOSEN: {sm} the trend (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", sm, cost_mult, late, control)
    v = B.run(f"roll week NQ ({sm} trend; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 18: {v}")
    open(os.path.join(H, "r18_rollweek_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
