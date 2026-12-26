"""Trying to break the learned entry (aim.py, 4R, expected net 1 %+): other learning settings, bars and targets, only NQ + ES in learning, no weekday / side / market features, random candidates and random days, years, long / short, hours, extra slippage.   python aimcheck.py 0..3"""
import sys; part = int(sys.argv[1]); from when import *; from sklearn.ensemble import HistGradientBoostingRegressor as HR
ms = ("NQ", "ES", "GOLD"); E = pd.concat([pd.read_pickle(f"{TMP}/when_{m}.pkl").assign(mk=i) for i, m in enumerate(ms)], ignore_index=True); E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); yr = E.day.dt.year.values; E["ny"] = (E.kind == "NY") * 1; FS = ["e", "ds", "age", "k", "k18", "oth", "wild", "p", "dayl", "dow", "sig", "y1", "y5", "v5", "v15", "v30", "v60", "v240", "sn", "ny", "st", "mk"]
def learn(c="g4", drop=(), only=None, **kw):
    F = [f for f in FS if f not in drop]; X = E[F].replace([np.inf, -np.inf], np.nan).values.astype(np.float32); y = E[c].clip(-1, 2).values; o = np.full(len(E), np.nan); base = np.ones(len(E), bool) if only is None else E.mk.isin(only).values; K = dict(max_iter=80, learning_rate=.04, max_leaf_nodes=8, min_samples_leaf=4000, l2_regularization=100); K.update(kw)
    for t in range(2017, 2027): a, b = base & (yr < t), yr == t; o[b] = HR(**K).fit(X[a], y[a]).predict(X[b])
    return o
def pick(h, c, m, bar): k = (E.mk.values == ms.index(m)) & (h - E.c.values >= bar); return E[k].sort_values("e", kind="stable").groupby(["d", "sn"]).head(1).assign(x=lambda r: r[c] - r.c)
def line(r): return " | ".join(f"{n} n {len(z)} {(z.x * z.u).mean():+.1f} (t {tt(z.x):+.1f})" if len(z) > 9 else f"{n} n {len(z)}" for n, j in (("17-19", 0), ("20-23", 1), ("23-26", 2)) for z in [r[r.per == j]]) + f" || all n {len(r)} t by day {tt(r.groupby('d').x.sum()):+.1f}"
if part == 0:
    h = learn(); g0 = np.random.default_rng(1)
    for m in ("NQ", "ES"):
        r = pick(h, "g4", m, .01); u = r.u; print(f"=== {m} main: {line(r)}\n  win {(r.x > 0).mean():.0%}, avg win {(r.x * u)[r.x > 0].mean():.0f} avg loss {(r.x * u)[r.x <= 0].mean():.0f} pts, median stop {(r.st * u).median():.0f} pts, median hour {int(r.e.median() // 60 + 18) % 24}:{int(r.e.median() % 60):02d}, NY-low kind {r.ny.mean():.0%}\n  by year: " + ", ".join(f"{y} {(q.x * q.u).mean():+.1f} ({len(q)})" for y, q in r.groupby(r.day.dt.year))); print("  buy lows: " + line(r[r.sn == -1])); print("  sell highs: " + line(r[r.sn == 1])); print("  by hour: " + ", ".join(f"{HN[k]} n {len(q)} {q.x.mean() * 100:+.1f}% t {tt(q.x):+.1f}" for k, q in r.groupby("hb") if len(q) > 15))
        for s in (.5, 1, 2): sl = s * (1 if m == "NQ" else .25); print(f"  extra slippage {sl} pts: all {((r.x * u) - sl).mean():+.1f} pts t {tt(r.x - sl / u):+.1f}")
        P = E[(E.mk == ms.index(m)) & (yr >= 2017)]; key = P.e.values * 10 + P.sn.values * 2 + P.per.values * 100000; order = np.argsort(key, kind="stable"); ks = key[order]; rk = r.e.values * 10 + r.sn.values * 2 + r.per.values * 100000; lo, hi = np.searchsorted(ks, rk), np.searchsorted(ks, rk, "right"); px = (P.g4 - P.c).values[order]; R = np.array([px[(lo + g0.random(len(lo)) * (hi - lo)).astype(int)].mean() for _ in range(2000)]); print(f"  against random candidates of the same minute, side and period: real {r.x.mean() * 100:+.2f} %, random {R.mean() * 100:+.2f} %, beats {np.mean(r.x.mean() > R):.1%}")
if part == 1:
    h = learn()
    for m in ("NQ", "ES"): print("=== " + m + " other bars"); [print(f"  {b:.1%}: {line(pick(h, 'g4', m, b))}") for b in (0, .005, .0075, .0125, .015, .02)]
if part == 2:
    for nm, kw in (("bigger trees", dict(max_leaf_nodes=16)), ("small leaves", dict(min_samples_leaf=1500)), ("large leaves", dict(min_samples_leaf=8000)), ("fewer rounds", dict(max_iter=40)), ("more rounds", dict(max_iter=160))): h = learn(**kw); print(f"{nm}"); [print(f"   {m} {line(pick(h, 'g4', m, .01))}") for m in ("NQ", "ES")]
if part == 3:
    for nm, kw in (("learn on NQ + ES only", dict(only=(0, 1))), ("learn on ES + gold only", dict(only=(1, 2))), ("no weekday, side, market", dict(drop=("dow", "sn", "mk"))), ("target 2R", dict(c="g2")), ("no sigma, yesterday, 5 days", dict(drop=("sig", "y1", "y5")))): h = learn(**kw); print(f"{nm}"); [print(f"   {m} {line(pick(h, kw.get('c', 'g4'), m, .01))}") for m in ("NQ", "ES")]
