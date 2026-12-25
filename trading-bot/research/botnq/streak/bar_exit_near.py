"""Around the find of bar_exit.py: neighbours (candle 3-30 minutes, stop 60-400), by year, one bot at a time, random entries that keep his SIDE rule, and accounts over 38 months.   python bar_exit_near.py"""
import numpy as np, pandas as pd, bar_exit as B, new_bar as N, factory as FA; from multiprocessing import Pool
RR = [(tf, "profit", 0, 0, S) for tf in (3, 5, 10, 15, 30) for S in (60, 100, 150, 200, 300, 400)]; BEST = (5, "profit", 0, 0, 200)
def mom(seed):                                                                            # random minute of the same hours; side = above / below the middle of the day so far, so it also trades with the move
    Z, f, g, d, X = N.prep("raw"); q = np.random.default_rng(seed); G = g.copy(); m = np.where(g[:, 2] >= 605, q.integers(605, 780, len(g)), q.integers(361, 600, len(g))); di = g[:, 0].astype(int); M = Z["M"]; C = N.S.setdefault("cf", pd.DataFrame(M["c"]).ffill(axis=1).values); mid = np.array([(np.nanmax(M["h"][a, :b + N.O]) + np.nanmin(M["l"][a, :b + N.O])) / 2 for a, b in zip(di, m)]); G[:, 2] = m; G[:, 1] = np.where(C[di, m + N.O - 1] >= mid, 1, -1); return B.run(B.path(Z, f, G, False), BEST)[0].mean()
if __name__ == "__main__":
    Z, f, g, d, X = N.prep("raw"); Q = B.path(Z, f, g); zo = N.prep("price"); Qo = B.path(*zo[:3]); tr = np.asarray(d < N.T.SPLIT); print("candle x stop: choosing / next year / 2018-23, points a trade")
    for r in RR: v, o = B.run(Q, r)[0], B.run(Qo, r)[0]; print(f"  {r[0]:2d}m stop {r[4]} | {v[tr].mean():+.2f} / {v[~tr].mean():+.2f} / {o.mean():+.2f} | win {np.mean(v>0):.0%}")
    v, ex = B.run(Q, BEST); o = B.run(Qo, BEST)[0]; print("by year", pd.Series(np.r_[o, v]).groupby(np.r_[zo[3].year, d.year]).agg(["size", "mean"]).round(2).T.to_string()); print("bot 1", round(v[X.bot.values == 0].mean(), 2), "bot 2", round(v[X.bot.values == 1].mean(), 2))
    with Pool(6) as p: z = np.array(p.map(mom, range(120), 5))
    print(f"ours {v.mean():+.2f}, random minute with the move {z.mean():+.2f}, beats {np.mean(z < v.mean()):.0%}")
    keep, last = [], (-1, -1)
    for i in range(len(g)):
        if g[i, 0] == last[0] and g[i, 2] <= last[1]: continue
        keep.append(i); last = (g[i, 0], ex[i])
    k = np.array(keep); R = FA.FIRM["MFFU Rapid 150K"]; up, dn = Q[0], Q[1]; e = (ex - g[:, 2]).astype(int); j = np.arange(len(g)); D = pd.DataFrame(dict(day=d[k], p=v[k], a=np.clip(np.minimum(dn[j, e][k], 201), 0, None), b=np.clip(up[j, e][k], 0, None))); print("one position at a time:", len(D), "trades, avg", round(D.p.mean(), 2), "win", round((D.p > 0).mean(), 3)); D = [(q.toordinal(), [(a, max(b, -a), max(a, c)) for a, b, c in zip(z.p, z.a, z.b)]) for q, z in D.groupby("day")]
    for n in (2, 3, 4, 6, 8, 10): E, L = FA.evals(R, D, n), FA.funds(R, D, n, 0); c = FA.path(R, D, E, L, 0)[0]; m = np.mean([FA.path(R, D, E, L, s)[0]["permonth"] for s in range(0, len(D) // 3, 8)]); print(f"  {n:2d} MNQ: ${sum(q[0] for w in D for q in w[1])*2*n/37.2:,.0f}/mo before accounts | bought {c['bought']} burned {c['failed']+c['funded_lost']} payouts {c['payouts']} net {c['net']:,.0f}, avg {m:,.0f}/mo")
