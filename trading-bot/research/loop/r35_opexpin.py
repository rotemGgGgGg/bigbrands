"""Round 35 - opex Friday pin: at 14:00 trade toward the nearest round strike, to 15:55 (NQ, sister ES).
    python loop\r35_opexpin.py [--check]   -> loop\r35_opexpin_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r19_qclose as Q
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
T14, FLAT, TICK = 1199, 1314, 0.25; GRID = {"NQ": {"small": 100, "large": 250}, "ES": {"small": 25, "large": 50}}
OPEX = {Q.third_friday(y, m) for y in range(2011, 2028) for m in range(1, 13)}


def trades(sym, g, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; G = GRID[sym][g]
    for s in S:
        d = s["d"].date()
        if d.year < 2012 or d.weekday() != 4 or ((d in OPEX) == control): continue
        p = float(s["c"][T14]); lv = round(p / G) * G; dist = lv - p
        if abs(dist) <= 2 * TICK or abs(dist) > 0.0025 * p: continue
        side = 1 if dist > 0 else -1; m = T14 + late; e = float(s["c"][m])
        if (lv - e) * side <= 0: continue
        h, l, c = s["h"], s["l"], s["c"]; x = None
        for j in range(m + 1, FLAT + 1):
            if (h[j] >= lv) if side == 1 else (l[j] <= lv): x = lv; break
        if x is None: x = float(c[FLAT])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((lv, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        for y in (2012, 2025):
            T = [r for r in trades("NQ", "small", detail=True) if r[0].year == y]
            say(f"check {y}: {len(T)} trades (grid 100)" + "".join(f"\n  {r[0].date()} strike {r[3]:.0f} entry {r[4]:.2f} exit {r[5]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp" for r in T[:3]))
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for g in ("small", "large"):
        a = S1.stat(trades("NQ", g), 2012, 2019); grid.append((g, a))
        say(f"  grid {g} ({GRID['NQ'][g]}): n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [x for x in grid if x[1][0] >= 30] or grid
    g, a = max(ok, key=lambda x: x[1][2])
    say(f"CHOSEN: grid {g} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", g, cost_mult, late, control)
    v = B.run(f"opex Friday pin NQ (grid {g}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 35: {v}")
    open(os.path.join(H, "r35_opexpin_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
