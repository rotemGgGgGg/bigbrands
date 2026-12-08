"""Round 29 - Monday after monthly opex: go with 09:30-10:00 to 15:55 (NQ, sister ES). Pre-registration: loop/RESULTS.md.
    python loop\r29_opexmon.py [--check]   -> loop\r29_opexmon_results.txt
"""
import os, sys, datetime as dt, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r19_qclose as Q
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, T10, FLAT = 930, 959, 1314
OPEXMON = {Q.third_friday(y, m) + dt.timedelta(3) for y in range(2011, 2028) for m in range(1, 13)}


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    for s in S:
        d = s["d"].date()
        if d.year < 2012 or d.weekday() != 0 or ((d in OPEXMON) == control): continue
        side = int(np.sign(float(s["c"][T10]) - float(s["o"][R0])))
        if side == 0: continue
        e = float(s["c"][T10 + late]); x = float(s["c"][FLAT])
        out.append((s["d"], side * (x - e) / e, S1.COSTS[sym] * cost_mult / e) + ((side, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012: " + ", ".join(str(r[0].date()) for r in T)); sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("Monday after opex NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 29: {v}")
    open(os.path.join(H, "r29_opexmon_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
