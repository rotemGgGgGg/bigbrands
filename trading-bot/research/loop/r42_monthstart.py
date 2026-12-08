"""Round 42 - long 09:30-10:30 on the month's first trading day(s) (NQ, sister ES).
    python loop\r42_monthstart.py   -> loop\r42_monthstart_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, X = 930, 989


def trades(sym, nd, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; mo = [s["d"].month for s in S]
    first = [i for i in range(1, len(S)) if mo[i] != mo[i - 1]]; sel = set(first) | ({i + 1 for i in first} if nd == 2 else set())
    for i, s in enumerate(S):
        if s["d"].year < 2012 or i == 0 or ((i in sel) == control): continue
        e = float(s["o"][R0 + late]); x = float(s["c"][X])
        out.append((s["d"], (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for nd in (1, 2):
        a = S1.stat(trades("NQ", nd), 2012, 2019); grid.append((nd, a))
        say(f"  first {nd} day(s): n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    nd, a = max(grid, key=lambda g: g[1][2])
    say(f"CHOSEN: first {nd} day(s) (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", nd, cost_mult, late, control)
    v = B.run(f"month-start first hour long NQ ({nd} day(s); sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 42: {v}")
    open(os.path.join(H, "r42_monthstart_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
