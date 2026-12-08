"""Round 48 - Friday 14:00-15:55 against the week-to-date move (NQ, sister ES).
    python loop\r48_friday.py   -> loop\r48_friday_results.txt
"""
import os, sys, datetime as dt, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r19_qclose as Q
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, T14, FLAT = 930, 1199, 1314
ROLLWK = {tuple((Q.third_friday(y, m) - dt.timedelta(d)).isocalendar()[:2]) for y in range(2011, 2028) for m in (3, 6, 9, 12) for d in (0, 7)}


def trades(sym, flt, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; out = []; wd = 3 if control else 4; Wd = {}
    for s in S: Wd.setdefault(tuple(s["d"].isocalendar()[:2]), []).append(s)
    hist = []
    for wk in sorted(Wd):
        ss = Wd[wk]; f = next((s for s in ss if s["d"].weekday() == wd), None)
        if f is None or wk in ROLLWK: continue
        W = float(f["c"][T14]) / float(ss[0]["o"][R0]) - 1; sd = np.std(hist[-20:], ddof=1) if len(hist) >= 20 else None; hist.append(W)
        if f["d"].year < 2012 or sd is None or (flt == "1sd" and abs(W) <= sd): continue
        side = -int(np.sign(W))
        if side == 0: continue
        e = float(f["c"][T14 + late]); x = float(f["c"][FLAT])
        out.append((f["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    say("\n## Choice on 2012-19 (highest t, n >= 100 else >= 30)")
    grid = []
    for f in ("all", "1sd"):
        a = S1.stat(trades("NQ", f), 2012, 2019); grid.append((f, a))
        say(f"  {f:3}: n {a[0]:4d} | avg {a[1]:+6.1f} bp | t {a[2]:+5.2f} | win {a[3]:.0f}%")
    ok = [g for g in grid if g[1][0] >= 100] or [g for g in grid if g[1][0] >= 30] or grid
    f, a = max(ok, key=lambda g: g[1][2])
    say(f"CHOSEN: {f} (2012-19 t {a[2]:+.2f}, n {a[0]})\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", f, cost_mult, late, control)
    v = B.run(f"Friday weekend de-risking NQ ({f}; sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 48: {v}")
    open(os.path.join(H, "r48_friday_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
