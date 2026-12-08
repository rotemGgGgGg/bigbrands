"""Round 40 - after an RTH crash day (z < -k), long 10:00 -> 15:55 next day (NQ, sister ES).
    python loop\r40_margincall.py   -> loop\r40_margincall_results.txt
"""
import os, sys, itertools, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, CL, T10, FLAT = 930, 1319, 959, 1314
VARS = list(itertools.product((2.0, 2.5), ("all", "fell")))


def trades(sym, k, flt, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    r = np.array([float(s["c"][CL]) / float(s["o"][R0]) - 1 for s in S])
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012 or (s["d"] - S[i - 1]["d"]).days > 4: continue
        z = r[i - 1] / r[i - 21:i - 1].std(ddof=1)
        if (abs(z) >= 1) if control else (z >= -k): continue
        if flt == "fell" and float(s["c"][T10]) >= float(s["o"][R0]): continue
        e = float(s["c"][T10 + late]); x = float(s["c"][FLAT])
        out.append((s["d"], (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for v in VARS:
        a = S1.stat(trades("NQ", *v), 2012, 2019); grid.append((v, a))
        say(f"  k {v[0]} {v[1]:4}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 30] or grid
    v, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {v[0]}, {v[1]} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", *v, cost_mult, late, control)
    r = B.run(f"margin-call open NQ (k {v[0]}, {v[1]}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 40: {r}")
    open(os.path.join(H, "r40_margincall_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
