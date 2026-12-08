"""Round 32 - lunch vacuum: big 12:00-13:30 move on low volume -> reverse 13:30-15:00 (NQ, sister ES).
    python loop\r32_lunch.py [--check]   -> loop\r32_lunch_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
A, Bm, X = 1079, 1169, 1259


def trades(sym, k, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    mv = np.array([float(s["c"][Bm]) / float(s["c"][A]) - 1 for s in S]); vol = np.array([float(s["v"][A + 1:Bm + 1].sum()) for s in S])
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012 or vol[i] <= 0: continue
        sd = mv[i - 20:i].std(ddof=1); med = np.median(vol[i - 20:i])
        if sd <= 0 or abs(mv[i]) <= k * sd or ((vol[i] > med) != control): continue
        side = -int(np.sign(mv[i])); e = float(s["c"][Bm + late]); x = float(s["c"][X])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((mv[i] / sd, vol[i] / med, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", 1.0, detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012 (k 1)")
        for r in T[:5]: say(f"  {r[0].date()} z {r[3]:+.2f} vol x{r[4]:.2f} entry {r[5]:.2f} exit {r[6]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for k in (1.0, 1.5):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"lunch vacuum reversal NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 32: {v}")
    open(os.path.join(H, "r32_lunch_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
