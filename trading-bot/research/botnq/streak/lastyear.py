"""All the best findings side by side on the last year only (minute bars, after fees, points per 1 MNQ first entry), and where the current hours rank among 288 other hour choices.   python lastyear.py -> lastyear.txt"""
import numpy as np, more as M, smart as Z, hours as H; from multiprocessing import Pool
Z.STR["B stop 200, 2 adds (old safe track)"] = (((540, 605, 175),), (10, 200, 2, 20)); Z.STR["current, range end 10:00"] = (((525, 600, 120),), (10, 250, 1, 20)); Z.STR["current, range end 10:10"] = (((525, 610, 110),), (10, 250, 1, 20))
def one(n):
    V, l, mon, _ = Z.weeks(n); o = []
    for f in (lambda m: m >= M.MID, lambda m: m < M.MID):
        p = np.array([t[0] for w, m in zip(V, mon) if f(m) for _, tr in w for t in tr]); k = np.flatnonzero(np.r_[True, p <= 0, True]); e = np.r_[0, p.cumsum()]
        o.append(f"trades {len(p)}, losers {(p<=0).sum()}, win {np.mean(p>0):.1%}, longest {(np.diff(k)-1).max()}, avg ${2*p.mean():+.1f}, avg win ${2*p[p>0].mean():.0f}, avg loss ${2*p[p<=0].mean():.0f}, worst ${2*p.min():.0f}, total ${2*p.sum():,.0f}, drawdown ${2*(np.maximum.accumulate(e)-e).max():,.0f}")
    return n, o
if __name__ == "__main__":
    print("last year from", M.MID)
    with Pool(10) as p:
        for n, o in p.imap(one, list(Z.STR)): print(f"\n{n}\n   last year: {o[0]}\n   before:    {o[1]}")
        Q = p.map(H.job, H.G + [(525, 605, 115)], 4)
    c = Q[-1][1]; T = lambda s: s["b"][1] * s["b"][2]; W = lambda s: 1 - s["b"][0] / s["b"][1]; A = [s for _, s in Q[:-1]]; print(f"\nlast year among {len(A)} hour choices: more points than current {sum(T(s) > T(c) for s in A)}, higher win rate {sum(W(s) > W(c) for s in A)}, profitable {sum(T(s) > 0 for s in A)}"); print("current", c["b"], "best by points", [(w, s["b"]) for w, s in sorted(Q[:-1], key=lambda z: -T(z[1]))[:3]])
