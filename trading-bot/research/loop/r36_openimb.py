"""Round 36 - opening-auction imbalance: heavy 09:30-09:34 volume -> fade the first 5 minutes, 09:35-10:05 (NQ, sister ES).
    python loop\r36_openimb.py   -> loop\r36_openimb_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, T935, T1005 = 930, 934, 964


def trades(sym, k, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    vol = np.array([float(s["v"][R0:R0 + 5].sum()) for s in S])
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012 or vol[i] <= 0: continue
        q = vol[i] / max(np.mean(vol[i - 20:i]), 1e-9)
        if (not 0.75 <= q <= 1.25) if control else (q <= k): continue
        side = -int(np.sign(float(s["c"][T935]) - float(s["o"][R0])))
        if side == 0: continue
        e = float(s["c"][T935 + late]); x = float(s["c"][T1005])
        out.append((s["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for k in (1.5, 2.0):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"opening imbalance fade NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 36: {v}")
    open(os.path.join(H, "r36_openimb_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
