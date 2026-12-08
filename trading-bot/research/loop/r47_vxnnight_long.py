"""Round 47 - long the 18:00 -> 09:30 overnight only when VXN is high vs its trailing year (NQ, sister ES).
    python loop\r47_vxnnight_long.py   -> loop\r47_vxnnight_long_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r34_voltarget as VT
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0 = 930; V = VT.V; VI = V.index.values; VV = V.values


def pct(d):
    p = np.searchsorted(VI, np.datetime64(d)) - 1
    if p < 252: return None
    return float((VV[p - 252:p] < VV[p]).mean())


def trades(sym, thr, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; lo = 1 - thr
    for s in S:
        if s["d"].year < 2012: continue
        q = pct(s["d"].normalize())
        if q is None or ((q <= (0.5 if thr == 0.5 else 0.33)) != control) and False: continue
        if control:
            if q > (0.5 if thr == 0.5 else 0.33): continue
        elif q <= thr: continue
        e = float(s["o"][late]); x = float(s["o"][R0])
        out.append((s["d"], (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} | VXN {V.index[0].date()} .. {V.index[-1].date()}")
    say("\n## Choice on 2012-19 (highest t, n >= 100)")
    grid = []
    for thr in (0.5, 0.67):
        a = S1.stat(trades("NQ", thr), 2012, 2019); grid.append((thr, a))
        say(f"  VXN pct > {thr:.0%}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or grid
    thr, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: VXN pct > {thr:.0%} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", thr, cost_mult, late, control)
    v = B.run(f"overnight long when VXN high NQ (> {thr:.0%}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 47: {v}")
    open(os.path.join(H, "r47_vxnnight_long_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
