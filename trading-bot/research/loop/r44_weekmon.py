"""Round 44 - after a bad week (z < -k), long Monday 10:00 -> 15:55 (NQ, sister ES).
    python loop\r44_weekmon.py   -> loop\r44_weekmon_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
CL, T10, FLAT = 1319, 959, 1314


def weeks(S):
    W = {}
    for i, s in enumerate(S): W.setdefault(tuple(s["d"].isocalendar()[:2]), []).append(i)
    return [W[k] for k in sorted(W)]


def trades(sym, k, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; Wk = weeks(S)
    wr = np.array([np.nan] + [float(S[Wk[j][-1]]["c"][CL]) / float(S[Wk[j - 1][-1]]["c"][CL]) - 1 for j in range(1, len(Wk))])
    for j in range(21, len(Wk) - 1):
        z = wr[j] / np.nanstd(wr[j - 20:j], ddof=1)
        if (abs(z) >= 0.5) if control else (z >= -k): continue
        s = S[Wk[j + 1][0]]
        if s["d"].year < 2012: continue
        e = float(s["c"][T10 + late]); x = float(s["c"][FLAT])
        out.append((s["d"], (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for k in (1.0, 1.5):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 30] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"weekly de-risking Monday NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 44: {v}")
    open(os.path.join(H, "r44_weekmon_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
