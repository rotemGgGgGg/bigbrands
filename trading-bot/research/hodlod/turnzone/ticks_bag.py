"""The 10R machine as an average of 12 (random resamples of earlier days), and the same learning on payoffs swapped between days (placebo).
python ticks_bag.py part K | placebo K | sum"""
import sys; A_ = sys.argv[1:]; from zones import *; from sklearn.ensemble import HistGradientBoostingRegressor as HR
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
E = pd.concat([pd.read_pickle(f"{TMP}/ticks_{m}.pkl") for m in ("NQ", "ES")], ignore_index=True); E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); no = {"m", "xs", "d", "day", "u", "R", "c", "per", "j", "sn", "dow", *[f"r{t}" for t in (4, 6, 10, 99)]}; F = [c for c in E if c not in no]; yr = E.day.dt.year.values; dd = pd.factorize(E.day)[0]
def fit(y, w):
    X = E[F].replace([np.inf, -np.inf], np.nan).values.astype(np.float32); h = np.full(len(E), np.nan)
    for t in range(2016, 2027): a, b = (yr < t) & (w > 0), yr == t; h[b] = HR(max_iter=100, learning_rate=.05, max_leaf_nodes=10, min_samples_leaf=2000, l2_regularization=100, early_stopping=False, random_state=1).fit(X[a], y[a], sample_weight=w[a]).predict(X[b])
    return h
def pick(h, r, bar): k = h - E.c.values >= bar; q = E[k].assign(g=r[k], net=(r - E.c.values)[k], h=h[k]).sort_values("e", kind="stable"); return q[~q.duplicated(["m", "d", "sn"])]
def line(q): return " | ".join(f"{n} n {len(z)} win {(z.net > 0).mean():.0%} {z.net.mean():+.2f}R {(z.net * z.R).mean():+.1f} pts (t {tt(z.net):+.1f}) risk {z.R.median():.0f}" for j, n in ((0, "16-19"), (1, "20-23"), (2, "23-26")) for z in [q[q.per == j]] if len(z) > 9)
if A_[0] == "part":
    h = 0
    for k in range(int(A_[1]) * 3, int(A_[1]) * 3 + 3): h = h + fit(E.r10.clip(-1.5, 12).values, np.random.default_rng(k).poisson(1, dd.max() + 1)[dd].astype(float)) / 12
    np.save(f"{TMP}/tbag{A_[1]}.npy", h)
elif A_[0] == "placebo":
    g = np.random.default_rng(int(A_[1])); key = pd.factorize(E.m + "_" + (E.e // 10).astype(str) + "_" + E.sn.astype(str) + "_" + (E.risk // .05).astype(str) + "_" + (E.day.dt.year * 4 + E.day.dt.quarter).astype(str))[0]; a, b = np.lexsort((g.random(len(E)), key)), np.lexsort((np.arange(len(E)), key)); r = np.empty(len(E)); r[b] = E.r10.values[a]; h = fit(np.clip(r, -1.5, 12), np.ones(len(E)))
    for bar in (0, .1): q = pick(h, r, bar); print(A_[1], bar, " ".join(f"{m} n {len(z)} {z.net.mean():+.2f}R t {tt(z.net):+.2f}" for m in ("NQ", "ES") for z in [q[q.m == m]]))
else:
    h = sum(np.load(f"{TMP}/tbag{k}.npy") for k in range(4)); np.save(f"{TMP}/tbag.npy", h); r = E.r10.values; g = np.random.default_rng(1); K = yr >= 2016
    for m in ("NQ", "ES"): print(m, "correlation said-real", " ".join(f"{np.corrcoef(h[k], r[k])[0, 1]:+.3f}" for j in (0, 1, 2) for k in [K & (E.m == m).values & (E.per == j).values]))
    for bar in (0, .05, .1, .15, .2): q = pick(h, r, bar); print(f"expects {bar:+.2f}R"); [print(f"  {m} {line(q[q.m == m])} || all t {tt(q.net[q.m == m]):+.1f}") for m in ("NQ", "ES")]
    q = pick(h, r, .1); ky = lambda z: (z.m == "NQ") * 10 ** 7 + (z.day.dt.year * 4 + z.day.dt.quarter - 8000) * 10 ** 4 + (z.e // 30) * 100 + (z.sn > 0) * 10 + np.minimum(z.risk // .07, 9); B = E[K]; bk = ky(B).values; o = np.argsort(bk, kind="stable"); bk = bk[o]; nr = (B.r10 - B.c).values[o]; lo, hi = np.searchsorted(bk, ky(q).values), np.searchsorted(bk, ky(q).values, "right")
    R = np.array([nr[(lo + g.random(len(lo)) * (hi - lo)).astype(int)] for _ in range(1000)]); print("\nbar .1 against random ticks (same half hour, side, risk size, quarter)"); [print(f"  {m} {n}: real {q.net[k].mean():+.2f}R random {R[:, k].mean():+.2f}R beats {np.mean(q.net[k].mean() > R[:, k].mean(1)):.1%}") for m in ("NQ", "ES") for j, n in ((0, "16-19"), (1, "20-23"), (2, "23-26")) for k in [((q.m == m) & (q.per == j)).values] if k.sum() > 9]
    for m in ("NQ", "ES"): z = q[q.m == m]; print(f"  {m} by year (R): " + ", ".join(f"{y} {a.net.mean():+.2f} ({len(a)})" for y, a in z.groupby(z.day.dt.year)))
    z = q[q.m == "NQ"]; print("  what NQ picks (median, against all): " + ", ".join(f"{f} {z[f].median():.2f}/{E[f][K & (E.m == 'NQ').values].median():.2f}" for f in ("e", "risk", "look", "wait", "pin", "pout", "wild", "fromlow", "fromhigh", "rvj", "sig", "y1", "y5", "d5", "d30", "d60", "d240", "L VWAP", "L 18:00 open")))
