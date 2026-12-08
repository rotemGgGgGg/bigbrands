"""Round 33 - fade the 15:30-16:00 move from 16:00 to 16:15 (NQ, sister ES). Pre-registration: loop/RESULTS.md.
    python loop\r33_postclose.py   -> loop\r33_postclose_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
T15, T1530, T16, T1615 = 1259, 1289, 1319, 1334


def trades(sym, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []
    for s in S:
        if s["d"].year < 2012: continue
        c = s["c"]; m = float(c[T1530]) - float(c[T15]) if control else float(c[T16]) - float(c[T1530])
        side = -int(np.sign(m))
        if side == 0: continue
        e = float(c[T16 + late]); x = float(c[T1615])
        out.append((s["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)} sessions) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)} sessions)")
    T = trades("NQ"); g = np.array([r[1] for r in T]); say(f"check: {len(T)} trades; gross avg {1e4 * g.mean():+.2f} bp, cost {1e4 * np.mean([r[2] for r in T]):.2f} bp")
    net = np.array([g - c for d, g, c in T if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("post-close fade NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 33: {v}")
    open(os.path.join(H, "r33_postclose_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
