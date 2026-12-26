"""Is the learned 09:30-10:30 lead real?  boot SEED: aimfix.py repeated, each year learning on a random resample of the earlier days.  dax: a machine with only portable features, learned on NQ + ES (earlier years), traded on NQ, ES and on DAX at its own open, which it never saw."""
import sys
if sys.argv[1] == "boot":
    s = int(sys.argv[2]); sys.argv = ["aimfix.py", "none"]; src = open("aimfix.py", encoding="utf-8").read().split('if sys.argv[1] == "main"')[0]; exec(src); dd = pd.factorize(E.day)[0]
    for k in range(s * 3, s * 3 + 3):
        g = np.random.default_rng(100 + k); o = np.full(len(E), np.nan); w0 = g.poisson(1, dd.max() + 1)[dd].astype(float); Y2 = E.g4.clip(-1, 2).values
        for t in range(2017, 2027): a, b = (yr < t) & (w0 > 0), yr == t; o[b] = HR(max_iter=60, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=4000, l2_regularization=100, early_stopping=False, random_state=1).fit(X[a], Y2[a], sample_weight=w0[a]).predict(X[b])
        out = []
        for m in ("NQ", "ES"): r = pick(o, m, "09:30-10:30"); out.append(f"{m} n {len(r)} {(r.x * r.u).mean():+.1f} pts t {tt(r.x):+.1f}, 2023-26 {(r.x * r.u)[r.per == 2].mean():+.1f}")
        print(k, " | ".join(out), flush=True)
else:
    from open_rule import *; from sklearn.ensemble import HistGradientBoostingRegressor as HR
    A = pd.read_pickle(f"{TMP}/open_rule.pkl"); F = cand("DAX", own("DAX")); E = pd.concat([A, F]).sort_values("e", kind="stable").reset_index(drop=True); FS = ["e", "ds", "k", "dayl", "up4", "y5", "y1", "st"]; X = E[FS].values.astype(np.float32); yr = E.day.dt.year.values; us = (E.m != "DAX").values
    for c in ("g4", "g99"):
        for leaf in (600, 2000):
            h = np.full(len(E), np.nan); y = E[c].clip(-1, 2).values
            for t in range(2017, 2027): a, b = us & (yr < t), yr == t; h[b] = HR(max_iter=60, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=leaf, l2_regularization=100, early_stopping=False, random_state=1).fit(X[a], y[a]).predict(X[b])
            print(f"\n{c}, smallest group {leaf}")
            for m in ("NQ", "ES", "DAX"):
                K = (E.m == m).values & (yr >= 2017); s = f"  {m:4} corr said-real {np.corrcoef(h[K], E[c].values[K])[0, 1]:+.3f}"
                for bar in (.01, .03): q = E[K & (h - E.c.values >= bar)]; q = q[~q.duplicated(["d", "sn"])]; q = q.assign(x=q[c] - q.c); s += f" | expects {bar:.0%}+: n {len(q)}" + (f" win {(q.x > 0).mean():.0%} {(q.x * q.u).mean():+.1f} pts t {tt(q.x):+.1f}, 2023-26 {(q.x * q.u)[q.per == 2].mean():+.1f}" if len(q) > 9 else "")
                print(s)
