"""Round 41 - fade the 10:30-11:30 move from 11:30 to 13:00 (European cash close) (NQ, sister ES).
    python loop\r41_euclose.py   -> loop\r41_euclose_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def trades(sym, flt, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    a, b, x_ = (1049, 1109, 1199) if control else (989, 1049, 1139)
    m = np.array([float(s["c"][b]) - float(s["c"][a]) for s in S])
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012: continue
        if flt == "1sd" and abs(m[i]) <= m[i - 20:i].std(ddof=1): continue
        side = -int(np.sign(m[i]))
        if side == 0: continue
        e = float(s["c"][b + late]); x = float(s["c"][x_])
        out.append((s["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for f in ("all", "1sd"):
        a = S1.stat(trades("NQ", f), 2012, 2019); grid.append((f, a))
        say(f"  {f:3}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    f, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: {f} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", f, cost_mult, late, control)
    v = B.run(f"European close fade NQ ({f}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 41: {v}")
    open(os.path.join(H, "r41_euclose_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
