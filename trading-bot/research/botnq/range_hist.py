"""The two range bots over history: signals a day, and win rate / P&L for a grid of targets and stops.
Stop entry one tick beyond the level + 1 tick slippage; points scale with price (quoted at NQ 27,000); cost 0.25 pt more; both in one minute = loss;
open at 16:00 = closed there. Placebo = the opposite side at the same minute and price.
    python botnq/range_hist.py -> botnq/range_hist.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); from dfr_zones import load
S = [s for s in load() if s["d"] >= pd.Timestamp("2018-01-01")]; OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
J = lambda m: m + 360; END = J(960); cut = S[-1]["d"] - pd.DateOffset(months=38)
BOTS = {"BOT1 00:00-06:00 until 10:00": (0, 360, 600), "BOT2 09:00-10:05 until 13:00": (540, 605, 780)}; ALL = []
TP, SL = np.array([3, 5, 8, 10, 15, 20.]), np.array([40, 60, 80, 100, 200, 400.])
def first(m): return np.where(m.any(1), m.argmax(1), 9999)
for nm, (a, b, e) in BOTS.items():
    R, P, Dd = [], [], []; n = 0
    for s in S:
        h, l, c, o = (s[k].astype(float) for k in "hlco"); hi, lo = h[J(a):J(b)].max(), l[J(a):J(b)].min()
        for sd, hit, lv in ((1, h[J(b):J(e)] > hi, hi), (-1, l[J(b):J(e)] < lo, lo)):
            if not hit.any(): continue
            k = J(b) + hit.argmax(); px = (max(lv + .25, o[k]) if sd == 1 else min(lv - .25, o[k])) + .25 * sd; q = px / 27000
            for side, st in ((sd, R), (-sd, P)):
                f, g = (h[k:END] - px, px - l[k:END]) if side == 1 else (px - l[k:END], h[k:END] - px); g = g.copy(); f = f.copy()
                g[0] = max(0, (px - c[k]) * side)                                       # entry minute: only what is known after entry
                if side != sd: f[0] = max(0, (c[k] - px) * side)
                ft, gt = first(f[None] >= (TP * q)[:, None]), first(g[None] >= (SL * q)[:, None]); last = (c[END-1] - px) * side / q
                st.append(np.where(ft[:, None] < gt[None], TP[:, None], np.where(gt[None] < 9999, -SL[None], last)) - .25 / q)
            Dd.append(s["d"])
    ALL.append((np.array(R), pd.DatetimeIndex(Dd)))
    R, P, Dd = np.array(R), np.array(P), pd.DatetimeIndex(Dd); w = Dd >= cut; nd = sum(s["d"] >= cut for s in S)
    say(f"\n## {nm}: last 38 months {w.sum()} trades on {nd} days ({w.sum()/nd:.2f} a day); 2018-> {len(R)}")
    for zn, z in (("38 months", w), ("2018 -> before", ~w)):
        say(f"   {zn}: win% (avg pts, t) | rows target, columns stop " + " ".join(f"{int(x):>18d}" for x in SL))
        for i, tp in enumerate(TP):
            say(f"      +{int(tp):2d}  " + "".join(f"{np.mean(R[z,i,j]>0):7.1%} ({R[z,i,j].mean():+5.1f},{R[z,i,j].mean()/R[z,i,j].std()*z.sum()**.5:+4.1f})" for j in range(len(SL))))
    say("   opposite side, 38 months, avg pts: " + " | ".join(f"+{int(TP[i])}/-{int(SL[j])} {P[w,i,j].mean():+.1f}" for i, j in ((1, 2), (1, 4), (3, 3), (5, 4))))
R = np.concatenate([a for a, _ in ALL]); Dd = ALL[0][1].append(ALL[1][1]); w = Dd >= cut
say(f"\n## BOTH, last 38 months: {w.sum()} trades (his v1: 1,777 trades, 22 losers = 98.76 %). losers / win% / total pts, one contract; then avg pts by year")
for i, tp in enumerate(TP): say(f"   +{int(tp):2d}  " + " | ".join(f"-{int(SL[j])}: {np.sum(R[w,i,j]<=0):3d} {np.mean(R[w,i,j]>0):.2%} {R[w,i,j].sum():+6.0f}" for j in range(len(SL))))
for i, j in ((1, 2), (1, 4), (3, 4)): say(f"   by year +{int(TP[i])}/-{int(SL[j])}: " + "  ".join(f"{y} {R[Dd.year==y,i,j].mean():+.1f}" for y in range(2018, 2027)))
open(os.path.join(H, "range_hist.md"), "w").write("\n".join(OUT) + "\n")
