"""A: all levels and features together. Does a learning machine know, at the touch, which zone will be the day's low / high? Learns only from earlier years, pooled over NQ, ES, gold.   python smart_touch.py -> smart_touch.txt"""
from zones import *; from sklearn.ensemble import HistGradientBoostingClassifier as HG; from sklearn.linear_model import LogisticRegression as LR; from sklearn.metrics import roc_auc_score as auc; from concurrent.futures import ThreadPoolExecutor as TP
E = pd.concat([pd.read_pickle(f"{TMP}/zones_{m}.pkl").assign(mk=i) for i, m in enumerate(("NQ", "ES", "GOLD"))], ignore_index=True); names = list(E.name.unique()); E["nm"] = np.where(E.plc == 0, E.name.map({n: i for i, n in enumerate(names)}), -1); w = .2; lo = lambda p: np.log(p / (1 - p)); E["lp"] = lo(E["p0.2"].clip(.01, .99))
F = ["lp", "wild", "rem", "min", "k", "oth", "v5", "v15", "v60", "v240", "yday", "y5", "gap", "sig", "age", "over", "dow", "side", "conf", "mk", "nm"]; X = E[F].replace([np.inf, -np.inf], np.nan).values.astype(np.float32); y = E["y0.2"].values; yr = E.day.dt.year.values; T = np.arange(2016, 2027)
def fit(t):
    a, b = yr < t, yr == t; g = HG(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=800, l2_regularization=20).fit(X[a], y[a]); l = LR().fit(X[a][:, :1], y[a]); return t, g.predict_proba(X[b])[:, 1], l.predict_proba(X[b][:, :1])[:, 1]
E["g"] = np.nan; E["b"] = np.nan
with TP(4) as p:
    for t, g, l in p.map(fit, T): E.loc[yr == t, "g"] = g; E.loc[yr == t, "b"] = l
Q = E[(yr >= 2016) & (E.plc == 0)]; print("walk-forward 2016-2026, real levels, zone .2 sigma. First touch of the day and side that reaches the bar, in time order. AUC .5 = coin")
def tr(r, c): v = r[c] - r.co; return f"{(v * r.u).mean():+.1f} pts (win {(v > 0).mean():.0%}, t {v.mean() / v.std() * len(v) ** .5:+.1f})"
E["co"] = E.mk.map({i: CO[m] for i, m in enumerate(("NQ", "ES", "GOLD"))}) / E.u; Q = E[(yr >= 2016) & (E.plc == 0)]
for i, m in enumerate(("NQ", "ES", "GOLD")):
    for n, a, b in (("2016-19", "2016", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("2023-26", "2023-07-01", "2027")):
        q = Q[(Q.mk == i) & (Q.day >= a) & (Q.day < b)]; print(f"{m:4} {n}: AUC map odds {auc(q['y0.2'], q.b):.3f}, machine {auc(q['y0.2'], q.g):.3f}")
        for nm, c in (("map", "b"), ("machine", "g")):
            for th in (.3, .4, .5): r = q[q[c] >= th].sort_values("min").groupby(["d", "side"]).head(1); print(f"     {nm:7} {th:.0%}+: {len(r):4d} zones, median {(r['min'].median() // 60 + 18) % 24:.0f}h, said {r[c].mean():.0%}, held {r['y0.2'].mean():.0%} | buy the touch, stop .2: 1R {tr(r, 'g0.2_1')}, 2R {tr(r, 'g0.2_2')}, close {tr(r, 'g0.2_9')}")
r0 = np.random.default_rng(1); a = (yr >= 2023) & (E.plc == 0).values; b = yr < 2023; g = HG(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=800, l2_regularization=20).fit(X[b], y[b]); base = auc(y[a], g.predict_proba(X[a])[:, 1]); print("what the machine uses (AUC lost when shuffled, 2023-26):", end=" "); o = []
for j, f in enumerate(F): Z = X[a].copy(); Z[:, j] = r0.permutation(Z[:, j]); o.append((base - auc(y[a], g.predict_proba(Z)[:, 1]), f))
print(", ".join(f"{f} {v:.3f}" for v, f in sorted(o, reverse=True)[:9]))
