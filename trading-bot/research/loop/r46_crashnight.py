"""Round 46 - after an RTH crash day (z < -k), short the overnight 16:00 -> 09:30 (NQ, sister ES).
    python loop\r46_crashnight.py   -> loop\r46_crashnight_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, CL = 930, 1319


def trades(sym, k, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    r = np.array([float(s["c"][CL]) / float(s["o"][R0]) - 1 for s in S])
    for i in range(21, len(S) - 1):
        s, n = S[i], S[i + 1]
        if s["d"].year < 2012 or (n["d"] - s["d"]).days > 4: continue
        z = r[i] / r[i - 20:i].std(ddof=1)
        if (abs(z) >= 1) if control else (z >= -k): continue
        e = float(s["c"][CL + late]); g = (float(s["c"][-1]) / e) * (float(n["o"][R0]) / float(n["o"][0])) - 1
        out.append((n["d"], -g, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for k in (1.5, 2.0):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 30] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"crash-day overnight short NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 46: {v}")
    open(os.path.join(H, "r46_crashnight_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
