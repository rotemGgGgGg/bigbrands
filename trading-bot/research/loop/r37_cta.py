"""Round 37 - first N-day close breakout -> next day 09:30-15:55 with it (NQ, sister ES).
    python loop\r37_cta.py   -> loop\r37_cta_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, CL, FLAT = 930, 1319, 1314


def trades(sym, N, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    cl = np.array([float(s["c"][CL]) for s in S]); up = np.zeros(len(S), bool); dn = np.zeros(len(S), bool)
    for i in range(N, len(S)):
        up[i] = cl[i] > cl[i - N:i].max(); dn[i] = cl[i] < cl[i - N:i].min()
    for i in range(N + 20, len(S) - 1):
        s = S[i + 1]
        if s["d"].year < 2012: continue
        for side, b in ((1, up), (-1, dn)):
            if not b[i]: continue
            first = not b[i - 20:i].any()
            if first == control: continue
            e = float(s["o"][R0 + late]); x = float(s["c"][FLAT])
            out.append((s["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for N in (50, 100):
        a = S1.stat(trades("NQ", N), 2012, 2019); grid.append((N, a))
        say(f"  N {N}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 30] or grid
    N, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: N {N} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", N, cost_mult, late, control)
    v = B.run(f"CTA first breakout NQ (N {N}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 37: {v}")
    open(os.path.join(H, "r37_cta_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
