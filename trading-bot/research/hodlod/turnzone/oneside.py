"""One end is in, the other is still open: buy toward the open end, stop .1 sigma beyond the end that is in, out at 16:45. Uses isin_*.pkl (odds from earlier years only).
Grid of 72: odds of this end x odds of the other end at most x latest hour x which map; one trade a day (first signal). Chosen 2020 - Jun 2023 on NQ + ES pooled (n 150+), judged after; walk-forward; random entries at the same minute, side, stop and quarter.   python oneside.py -> oneside.txt"""
from zones import *; import itertools; from open_rule import rnd
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
L = []
for m in ("NQ", "ES", "GOLD"):
    E = pd.read_pickle(f"{TMP}/isin_{m}.pkl"); E = E[E.day >= "2016"]; K = E[["d", "e", "sn", "old map", "new machine"]].copy(); K["sn"] = -K.sn; E = E.merge(K.rename(columns={"old map": "o old map", "new machine": "o new machine"}), on=["d", "e", "sn"]); L.append(E.assign(m=m))
E = pd.concat(L).sort_values(["e", "sn"], kind="stable"); E["x"] = E.close - E.c; E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); GR = list(itertools.product((.7, .8, .9), (1, .6, .4, .25), (960, 1080, 1290), ("old map", "new machine")))
def take(r): a, b, h, k = r; q = E[(E[k] >= a) & (E["o " + k] <= b) & (E.e < h)]; return q[~q.duplicated(["m", "d"])]
nm = lambda r: f"this end {r[0]:.0%}+, other end at most {r[1]:.0%}, before {int(r[2] // 60 + 18) % 24}:{r[2] % 60:02d}, {r[3]}"
def ln(q): return " | ".join(f"{n} n {len(z)} right {z.y.mean():.0%} win {(z.x > 0).mean():.0%} {(z.x * z.u).mean():+.1f} pts (t {tt(z.x):+.1f})" for n, j in (("2016-19", 0), ("2020-23", 1), ("2023-26", 2)) for z in [q[q.per == j]] if len(z) > 9)
T = {r: take(r) for r in GR}; ix = lambda q, j: q.x[(q.per == j) & (q.m != "GOLD")]; S = sorted(((tt(ix(q, 1)), tt(ix(q, 2)), tt(ix(q, 0)), r) for r, q in T.items() if len(ix(q, 1)) >= 150), key=lambda s: -s[0]); A = np.array([s[:3] for s in S]); print(f"{len(S)} rules: positive 2020-23 {np.mean(A[:, 0] > 0):.0%}, judge {np.mean(A[:, 1] > 0):.0%}, 2016-19 {np.mean(A[:, 2] > 0):.0%}; rank agreement with judge {pd.Series(A[:, 0]).corr(pd.Series(A[:, 1]), method='spearman'):+.2f}")
for s in S[:4]: print("\n" + nm(s[3])); [print(f"  {m:4} {ln(T[s[3]][T[s[3]].m == m])}") for m in ("NQ", "ES", "GOLD")]
P = T[S[0][3]]; print("\nPICK against random entries")
for m in ("NQ", "ES", "GOLD"):
    for j, n in ((1, "2020-23"), (2, "2023-26")): z = P[(P.m == m) & (P.per == j)]; b = rnd(z, world(m), 99, 150); print(f"  {m} {n}: gross {z.close.mean() * 100:+.1f} random {b.mean() * 100:+.1f} % sigma, beats {np.mean(z.close.mean() > b):.0%}")
o = []
for y in range(2019, 2027): r = max(((tt(q.x[(q.day.dt.year < y) & (q.m != "GOLD")]), i, r) for i, (r, q) in enumerate(T.items()) if ((q.day.dt.year < y) & (q.m != "GOLD")).sum() >= 150))[2]; o.append(T[r][T[r].day.dt.year == y])
q = pd.concat(o); print("\nchosen again every year, 2019-2026"); [print(f"  {m:4} n {len(z)} win {(z.x > 0).mean():.0%} {(z.x * z.u).mean():+.1f} pts t {tt(z.x):+.1f} | " + ", ".join(f"{y} {(a.x * a.u).mean():+.1f}" for y, a in z.groupby(z.day.dt.year))) for m in ("NQ", "ES", "GOLD") for z in [q[q.m == m]]]
