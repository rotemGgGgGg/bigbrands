"""Trying to break tighten.py's pick (at once, stop .3 sigma, trail .5 sigma, signals from 09:30).   python tightcheck.py main | python tightcheck.py placebo SEED (every trade moved to another day of the quarter, same minute and side; the choice among 320 versions repeated on NQ)"""
import sys; A_ = sys.argv[1:]; from tighten import *
R_ = (0, .3, "trail .5", 930, 0); QT = lambda q: (q.day.dt.year * 4 + q.day.dt.quarter).values
def swap(q, W, g):                                                                        # same minute, side and stop distance, other day of the quarter
    qt = (W["day"].year * 4 + W["day"].quarter).values; ok = np.isfinite(W["u"]) & (W["day"] >= pd.Timestamp("2015-12-01")); pool = {a: np.flatnonzero((qt == a) & ok) for a in np.unique(qt)}; r = q.copy(); r["d"] = [g.choice(pool[a]) for a in QT(q)]; r["c"] = q.c.values * q.u.values / W["u"][r.d.values]; r["u"] = W["u"][r.d.values]; return r
if A_[0] == "main":
    out = {}
    for m in ("NQ", "ES"):
        q = P[(P.m == m) & (P.e >= 930)].reset_index(drop=True); W = world(m); f = lambda r, **k: sim(r, m, k.pop("en", 0), k.pop("sts", (.3,)), k.pop("exs", ("trail .5",)), **k); x = list(f(q).values())[0]; v = x * q.u.values; per = q.per.values; y = q.day.dt.year.values; three = lambda z, w=None: " | ".join(f"{(z * q.u.values)[k].mean():+.1f} (t {tt(z[k]):+.1f})" for j in (0, 1, 2) for k in [(per == j) & (True if w is None else w) & np.isfinite(z)]); k = per > 0; w = v[k]
        print(f"\n=== {m} 2020-2026: n {k.sum()} win {(w > 0).mean():.0%} {w.mean():+.1f} pts ${w.mean() * USD[m]:+.1f}, W {w[w > 0].mean():.0f} L {w[w <= 0].mean():.0f}, median stop {(.3 * q.u[k]).median():.0f}, worst {w.min():.0f}, deepest fall {seq(w):.0f}, losing run {max(np.diff(np.flatnonzero(np.r_[True, w > 0, True]))) - 1}, total ${w.sum() * USD[m]:.0f}, without the best 10 {np.sort(w)[:-10].mean():+.1f}\n  2016-19 | 2020-23 | 2023-26\n  as is        " + three(x))
        print("  buy          " + three(x, (q.sn == -1).values)); print("  sell         " + three(x, (q.sn == 1).values)); print("  +2 ticks     " + three(list(f(q, extra=.5).values())[0]))
        for dl in (5, 15): z = q.copy(); z["e"] += dl; print(f"  {dl:2} min late  " + three(list(f(z).values())[0]))
        for lab, a, b in (("09:30-10:30", 930, 990), ("10:30-12", 990, 1080)): print(f"  {lab:13}" + three(x, ((q.e >= a) & (q.e < b)).values))
        print("  by year " + ", ".join(f"{t} {v[y == t].mean():+.1f} ({(y == t).sum()})" for t in np.unique(y)))
        g = np.random.default_rng(7); B = np.array([[list(f(r).values())[0][per == j].mean() for j in (0, 1, 2)] for _ in range(60) for r in [swap(q, W, g)]]); real = [x[per == j].mean() for j in (0, 1, 2)]; print("  random days, same minute and side (% sigma net): " + " | ".join(f"real {real[j] * 100:+.1f} random {B[:, j].mean() * 100:+.1f} z {(real[j] - B[:, j].mean()) / B[:, j].std():+.1f}" for j in (0, 1, 2)))
    print("\nneighbouring odds, NQ and ES, same exits, t 2020-23 / judge")
    for a in (.85, .9, .93, .95):
        s = f"  this end {a:.0%}: "
        for b in (.15, .25, .35, .5): z = take((a, b, 1080, "old map")); s += f"  other {b:.0%} " + " ".join(f"{tt(x[(r.per == 1).values]):+.1f}/{tt(x[(r.per == 2).values]):+.1f}" for m in ("NQ", "ES") for r in [z[(z.m == m) & (z.e >= 930)]] for x in [sim(r, m, 0, (.3,), ("trail .5",))[.3, "trail .5"]])
        print(s)
else:
    q = P[P.m == "NQ"].reset_index(drop=True); W = world("NQ"); g = np.random.default_rng(int(A_[1])); y = q.day.dt.year.values; per = q.per.values; L_ = []
    for it in range(-1 if A_[1] == "1" else 0, 9):
        r = q if it < 0 else swap(q, W, g); RR = {en: sim(r, "NQ", en) for en in EN_}; M = {}
        for v in GR: x = RR[v[0]][v[1], v[2]].copy(); x[(q.e < v[3]).values | (((q.oth_ix < v[4]) | q.oth_ix.isna()).values & (v[4] > 0))] = np.nan; M[v] = x
        best = lambda K: max((tt(x[k]), i, v) for i, (v, x) in enumerate(M.items()) for k in [np.isfinite(x) & K] if k.sum() >= 150); c = best(per == 1); x = M[c[2]]; o = np.full(len(q), np.nan)
        for t in range(2019, 2027): b = best(y < t)[2]; o[y == t] = M[b][y == t]
        L_.append((it, c[0], tt(x[np.isfinite(x) & (per == 2)]), tt(o[np.isfinite(o)])))
    for l in L_: print(*[round(float(a), 2) for a in l])
