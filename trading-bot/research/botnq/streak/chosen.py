"""The chosen faster version of B: same entries, target 10, stop 250, ONE add at -20. Losers, months, random years (2,000).   python chosen.py -> chosen.txt, chosen_trades.csv"""
import numpy as np, pandas as pd, speed as S, more as M; from multiprocessing import Pool
N = "B stop 250, 1 add"; C = (10, 250, 1, 20); S.SETS[N] = ((M.B,), C, {})
def job(a): e, f, w = a; return a, S.summ([S.life(S.R["150K"], P, S.full(C), ("fix", e), ("fix", f), legs=2) for P in S.paths(N, w, 2000, 5)], 200)
if __name__ == "__main__":
    T = M.join(M.window("raw", M.B, cfg=C)); d = M.Z()["days"][T[:, 0].astype(int)]; p = T[:, 4]; w = p > 0; k = T[:, 6]; pd.DataFrame(dict(day=d.date, side=T[:, 1], minute=T[:, 2], level=T[:, 3], pts=p.round(2), adds=k, worst=T[:, 7].round(2))).to_csv("chosen_trades.csv", index=False)
    r = np.diff(np.flatnonzero(np.r_[True, ~w, True])) - 1; m = pd.Series(p, d).groupby(d.to_period("M")).sum(); c = np.r_[0, p.cumsum()]; print(f"{len(p)} trades, {(~w).sum()} losers, win {w.mean():.1%}, longest {r.max()}, average run {r.mean():.0f}, points {p.sum():,.0f}, mean {p.mean():+.2f}, average winner {p[w].mean():.1f}, average loser {p[~w].mean():.0f}, worst {p.min():.0f}, largest drop {(np.maximum.accumulate(c)-c).max():.0f}, months in profit {(m>0).sum()}/{len(m)}, with an add {np.mean(k>0):.0%}, full stops {(T[:,7]>=250).sum()}")
    print("losers:", [(str(x.date()), round(float(y))) for x, y in zip(d[~w], p[~w])]); print("losers per MNQ in $:", (2 * p[~w]).round().astype(int).tolist())
    J = [(e, f, w) for e, f in ((4, 4), (6, 4), (8, 4), (8, 5), (10, 4), (10, 5), (16, 4)) for w in ("same", "x2", "old")]
    with Pool(12) as q:
        for (e, f, w), v in q.imap(job, J, 1): print(f"  {e:2d} then {f} {w:4s} {S.fm(v)}")
