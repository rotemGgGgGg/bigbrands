"""Ticks only in the map's direction: this end of the day in with at least a, the other end at most b; tight stop at the tick, big target. 300 rules, chosen on 2020 - Jun 2023 (NQ + ES, n 150+), judged after.   python ticks_dir.py"""
import itertools; from zones import *
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
E = pd.concat([pd.read_pickle(f"{TMP}/ticks_{m}.pkl") for m in ("NQ", "ES")], ignore_index=True).sort_values("e", kind="stable"); E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); E = E[(E.e >= 540) & (E.e < 1200)]; S = []
for a, b, (h0, h1), rk, t in itertools.product((.5, .7, .8, .85, .9), (.25, .4, 1), ((540, 930), (930, 990), (930, 1080), (930, 1200)), (.05, .1), (4, 6, 10, 99)):
    q = E[(E.pin >= a) & (E.pout <= b) & (E.e >= h0) & (E.e < h1) & (E.risk >= rk)]; q = q[~q.duplicated(["m", "d"])]; x = q[f"r{t}"] - q.c
    if (q.per == 1).sum() >= 150: S.append((tt(x[q.per == 1]), tt(x[q.per == 2]), tt(x[q.per == 0]), (a, b, h0, h1, rk, t), q.assign(net=x)))
S.sort(key=lambda s: -s[0]); A = np.array([s[:3] for s in S]); print(f"{len(S)} rules: positive 2020-23 {np.mean(A[:, 0] > 0):.0%}, judge {np.mean(A[:, 1] > 0):.0%}, 2012-19 {np.mean(A[:, 2] > 0):.0%}; rank agreement with judge {pd.Series(A[:, 0]).corr(pd.Series(A[:, 1]), method='spearman'):+.2f}")
for s in S[:6]: print("\n", s[3]); [print(f"  {m} " + " | ".join(f"{n} n {len(z)} win {(z.net > 0).mean():.0%} {z.net.mean():+.2f}R {(z.net * z.R).mean():+.1f} pts (t {tt(z.net):+.1f}) risk {z.R.median():.0f}" for j, n in ((0, "12-19"), (1, "20-23"), (2, "23-26")) for z in [s[4][(s[4].m == m) & (s[4].per == j)]] if len(z) > 9)) for m in ("NQ", "ES")]
