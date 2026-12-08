"""Rounds 52 / 53 - long the monthly opex week / short the week after (NQ, sister ES), chained intra-session.
    python loop\r52_opexweek.py 52|53
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
import r19_qclose as Q
R0, X = 930, 1314
OPEXWK = {tuple(Q.third_friday(y, m).isocalendar()[:2]) for y in range(2011, 2028) for m in range(1, 13)}


def nextwk(w):
    import datetime as dt
    d = dt.date.fromisocalendar(w[0], w[1], 1) + dt.timedelta(7); return tuple(d.isocalendar()[:2])


AFTER = {nextwk(w) for w in OPEXWK}


def trades(sym, which, cost_mult=1.0, late=0, control=False):
    S = S1.load(sym); cost = S1.COSTS[sym] * cost_mult; Wd = {}; out = []
    for s in S: Wd.setdefault(tuple(s["d"].isocalendar()[:2]), []).append(s)
    sel = OPEXWK if which == 52 else AFTER; side = 1 if which == 52 else -1
    for wk in sorted(Wd):
        ss = Wd[wk]
        if ss[-1]["d"].year < 2012 or len(ss) < 3 or ((wk in sel) == control): continue
        g = 1.0
        for k, s in enumerate(ss):
            a = float(s["o"][R0 + late]) if k == 0 else float(s["o"][0])
            b = float(s["c"][X + late]) if k == len(ss) - 1 else float(s["c"][-1])
            g *= b / a
        e = float(ss[0]["o"][R0 + late]); out.append((ss[-1]["d"], side * (g - 1), cost / e))
    return out


if __name__ == "__main__":
    rnd = int(sys.argv[1]); OUT = []
    def say(x=""): print(x, flush=True); OUT.append(x)
    net = np.array([g - c for d, g, c in trades("NQ", rnd) if d.year <= 2019])
    say(f"## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", rnd, cost_mult, late, control)
    v = B.run(("long opex week" if rnd == 52 else "short the week after opex") + " NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round {rnd}: {v}")
    open(os.path.join(H, f"r{rnd}_{'opexweek' if rnd == 52 else 'postopex'}_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
