"""Average of many models (each on a random resample of the earlier days), portable features, target 4R, learned on NQ + ES only; traded on NQ, ES and the never-seen DAX. Main bar fixed before running: expects 2 %+ net.
python bag.py main | python bag.py placebo SEED (payoffs swapped between days: same market, minute, side, distance group)"""
from open_rule import *; from sklearn.ensemble import HistGradientBoostingRegressor as HR; from concurrent.futures import ThreadPoolExecutor as TP
FS = ["e", "ds", "k", "dayl", "up4", "y5", "y1", "st"]; f = f"{TMP}/bag_in.pkl"
if not os.path.exists(f): pd.concat([pd.read_pickle(f"{TMP}/open_rule.pkl"), cand("DAX", own("DAX"))]).sort_values("e", kind="stable").reset_index(drop=True).to_pickle(f)
E = pd.read_pickle(f); yr = E.day.dt.year.values; us = (E.m != "DAX").values; X = E[FS].values.astype(np.float32); dd = pd.factorize(E.day)[0]
def bag(y, B, seed=0):
    def one(a_):
        t, k = a_; w = np.random.default_rng(1000 * seed + k).poisson(1, dd.max() + 1)[dd].astype(float); a, b = us & (yr < t) & (w > 0), yr == t; return b, HR(max_iter=60, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=600, l2_regularization=100, early_stopping=False, random_state=1).fit(X[a], y[a], sample_weight=w[a]).predict(X[b])
    o = np.zeros(len(E))
    with TP(4) as p:
        for b, v in p.map(one, [(t, k) for t in range(2017, 2027) for k in range(B)]): o[b] += v / B
    return o
def pick(h, g, m, bar): K = (E.m.isin(m)).values & (yr >= 2017) & (h - E.c.values >= bar); q = E[K].assign(x=g[K] - E.c.values[K], g=g[K]); return q[~q.duplicated(["m", "d", "sn"])]
byday = lambda q: tt(q.groupby("day").x.sum())
if sys.argv[1] == "main":
    g = E.g4.values; h = bag(E.g4.clip(-1, 2).values, 24)
    for bar in (.01, .02, .03, .04): print(f"\nexpects {bar:.0%}+"); [print(f"  {m:4}{line(q)} || n {len(q)} t {tt(q.x):+.1f}") for m in ("NQ", "ES", "DAX") for q in [pick(h, g, [m], bar)]]; q = pick(h, g, ["NQ", "ES", "DAX"], bar); print(f"  all three together, t by day {byday(q):+.1f}, 2023-26 {byday(q[q.per == 2]):+.1f}")
    print("\nmain bar 2 %: sides, random entries (same minute, side, stop, quarter), years")
    for m in ("NQ", "ES", "DAX"):
        q = pick(h, g, [m], .02); W = own(m) if m == "DAX" else world(m); v = q.x * q.u; print(f"  {m}: avg win {v[v > 0].mean():.0f} loss {v[v <= 0].mean():.0f}, longest losing run {max(np.diff(np.flatnonzero(np.r_[True, (v > 0).values, True]))) - 1}")
        for s, n in ((-1, "buy lows"), (1, "sell highs")): z = q[q.sn == s]; b = rnd(z, W, 4); print(f"     {n} n {len(z)} net {(z.x * z.u).mean():+.1f} pts t {tt(z.x):+.1f}; gross {z.g.mean() * 100:+.1f} random {b.mean() * 100:+.1f} % sigma, beats {np.mean(z.g.mean() > b):.0%}")
        print("     " + ", ".join(f"{y} {(a.x * a.u).mean():+.1f} ({len(a)})" for y, a in q.groupby(q.day.dt.year)))
else:
    s = int(sys.argv[2])
    for k in range(s * 3, s * 3 + 3):
        r = np.random.default_rng(k); key = pd.factorize(E.m + "_" + E.e.astype(str) + "_" + E.sn.astype(str) + "_" + pd.Series(np.digitize(E.ds, (.15, .22))).astype(str))[0]; a, b = np.lexsort((r.random(len(E)), key)), np.lexsort((np.arange(len(E)), key)); ps = np.empty(len(E), int); ps[b] = a; g = E.g4.values[ps]; h = bag(np.clip(g, -1, 2), 6, k + 1); print(k, " ".join(f"{'+'.join(m)} n {len(q)} t {byday(q):+.2f}" for m in (["NQ"], ["ES"], ["DAX"], ["NQ", "ES", "DAX"]) for q in [pick(h, g, m, .02)]), flush=True)
