"""Round 39 - NQ / ES opposite overnight moves -> trade NQ toward ES's direction 09:30-12:00 (sister: the mirror on ES).
    python loop\r39_nqes_div.py   -> loop\r39_nqes_div_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, X12 = 930, 1079


def trades(trd, k, cost_mult=1.0, late=0, control=False):
    oth = "ES" if trd == "NQ" else "NQ"; T = {s["d"]: s for s in S1.load(trd)}; O = {s["d"]: s for s in S1.load(oth)}
    days = sorted(set(T) & set(O)); cost = S1.COSTS[trd] * cost_mult; out = []
    r = lambda s: float(s["o"][R0]) / float(s["o"][0]) - 1
    d = np.array([r(T[x]) - r(O[x]) for x in days])
    for i in range(20, len(days)):
        x = days[i]
        if x.year < 2012: continue
        rt, ro = r(T[x]), r(O[x]); sd = d[i - 20:i].std(ddof=1)
        if sd <= 0 or abs(d[i]) <= k * sd or ((np.sign(rt) == np.sign(ro)) != control) or ro == 0: continue
        side = int(np.sign(ro)); s = T[x]; e = float(s["o"][R0 + late]); xx = float(s["c"][X12])
        out.append((x, side * (xx - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 100 else >= 30)")
    grid = []
    for k in (1.5, 2.0):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or [g for g in grid if g[1][0] >= 30] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"NQ/ES overnight divergence NQ (k {k}; sister = mirror on ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 39: {v}")
    open(os.path.join(H, "r39_nqes_div_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
