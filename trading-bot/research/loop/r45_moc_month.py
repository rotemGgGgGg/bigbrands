"""Round 45 - month-end last hour 15:00-15:59 against the month-to-date move (NQ, sister ES).
    python loop\r45_moc_month.py   -> loop\r45_moc_month_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
CL, T15 = 1319, 1259


def trades(sym, k, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; mo = [s["d"].month for s in S]
    cl = np.array([float(s["c"][CL]) for s in S]); r = np.diff(np.log(cl), prepend=np.nan)
    ends = [i for i in range(len(S) - 1) if mo[i] != mo[i + 1]]
    for p, i in zip(ends[:-1], ends[1:]):
        a = i - 1 if control else i
        if S[a]["d"].year < 2012 or a - p < 3 or a < 22: continue
        mtd = float(S[a]["c"][T15]) / cl[p] - 1; sg = np.std(r[a - 20:a], ddof=1) * np.sqrt(a - p)
        if k and abs(mtd) <= k * sg: continue
        side = -int(np.sign(mtd))
        if side == 0: continue
        e = float(S[a]["c"][T15 + late]); x = float(S[a]["c"][CL])
        out.append((S[a]["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 30)")
    grid = []
    for k in (0, 1.0):
        a = S1.stat(trades("NQ", k), 2012, 2019); grid.append((k, a))
        say(f"  k {k}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 30] or grid
    k, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: k {k} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", k, cost_mult, late, control)
    v = B.run(f"month-end MOC hour NQ (k {k}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 45: {v}")
    open(os.path.join(H, "r45_moc_month_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
