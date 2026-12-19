"""Round 31 - wide overnight range -> fade the overnight move 09:30 -> 12:00 (NQ, sister ES).
    python loop\r31_onexhaust.py [--check]   -> loop\r31_onexhaust_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import rolls as RL
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, X12 = 930, 1079


def trades(sym, cost_mult=1.0, late=0, control=False, detail=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; G = RL.gaps(sym, S)
    onr = [float(s["h"][:R0].max() - s["l"][:R0].min()) for s in S]
    for i in range(1, len(S)):
        if S[i]["d"] in G: onr[i] = onr[i - 1]                              # keep the gap out of the next 20 days' average
    for i in range(21, len(S)):
        s = S[i]
        if s["d"].year < 2012 or s["d"] in G: continue                     # roll session: the gap fakes the overnight range (loop/rolls.py)
        q = onr[i] / np.mean(onr[i - 20:i])
        if (not 0.75 <= q <= 1.25) if control else (q <= 1.5): continue
        side = -int(np.sign(float(s["o"][R0]) - float(s["o"][0])))
        if side == 0: continue
        e = float(s["o"][R0 + late]); x = float(s["c"][X12])
        out.append((s["d"], side * (x - e) / e, cost / e) + ((q, side, e, x) if detail else ()))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    if "--check" in sys.argv:
        T = [r for r in trades("NQ", detail=True) if r[0].year == 2012]
        say(f"check: {len(T)} trades in 2012")
        for r in T[:5]: say(f"  {r[0].date()} range x{r[3]:.2f} side {r[4]:+d} entry {r[5]:.2f} exit {r[6]:.2f} -> {1e4 * (r[1] - r[2]):+.1f} bp")
        sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("overnight exhaustion fade NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 31: {v}")
    open(os.path.join(H, "r31_onexhaust_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
