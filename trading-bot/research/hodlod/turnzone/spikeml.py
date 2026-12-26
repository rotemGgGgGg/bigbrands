"""Can anything known at the entry tell the good extreme from the bad one? Machine on spike.py's events: volume at the push, wicks, levels, clock, map, the other index. Learns on earlier years only; fade and follow; NQ.
python spikeml.py feat ; learn STOP TARGET fade|follow real|shuffled ; """
from spike2 import *; from sklearn.ensemble import HistGradientBoostingClassifier as HG; from sklearn.metrics import roc_auc_score as auc
def feat(mk="NQ"):
    E, V, Y = load(mk); fk = np.array([f[3] == "limit" for f in fam()]); k = fk[E.f.values]; E, V, Y = E[k].reset_index(drop=True), V[k], Y[k]; W = world(mk); X = W["X"]; u = W["u"]; Z = dict(np.load(os.path.expanduser(f"~/edge-data/databento/{mk}.npz"))); print(list(Z)); t = pd.to_datetime(Z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); mn = np.asarray((t.hour * 60 + t.minute - 1080) % 1440); q = pd.DatetimeIndex(W["day"]).get_indexer((t + pd.Timedelta(hours=6)).normalize()); g0 = (mn < M1) & (q >= 0); v = np.zeros((len(u), M1), np.float32); v[q[g0], mn[g0]] = Z["v"][g0]
    base = pd.DataFrame(v).rolling(20, min_periods=10).mean().shift().values; cv = np.c_[np.zeros(len(u)), np.cumsum(v, 1)]; cb = np.c_[np.zeros(len(u)), np.cumsum(base, 1)]; d, m, g, P = E.d.values, E.m.values, E.g.values, (E.P * E.g).values; U = u[d]; F = {}
    for n in (1, 3, 10, 30): a = np.maximum(m - n, 0); F[f"vol{n}"] = np.log((cv[d, m] - cv[d, a] + 1) / (cb[d, m] - cb[d, a] + 1))
    LV_ = {1: levels(W, mk, -1)[0], -1: levels(W, mk, 1)[0]}
    for nm in LV_[1]:
        x = np.zeros(len(E))
        for s in (1, -1): p, vf = LV_[s][nm]; j = g == s; pv = p[d[j], m[j]] if p.ndim == 2 else p[d[j]]; x[j] = np.where(m[j] >= vf, (P[j] - pv) / U[j], np.nan)
        F["lv " + nm] = np.clip(x, -1, 1)
    for s in (1, -1):
        H, L, C, O = fr2(X, s); j = g == s; dj, mj, pj, uj = d[j], m[j], P[j], U[j]
        for n in (1, 5, 15, 30, 60, 240): F.setdefault(f"mv{n}", np.zeros(len(E)))[j] = (pj - C[dj, np.maximum(mj - n, 0)]) / uj
        lo, hi = np.minimum.accumulate(L, 1), np.maximum.accumulate(H, 1); F.setdefault("daylow", np.zeros(len(E)))[j] = (pj - lo[dj, mj - 1]) / uj; F.setdefault("dayhigh", np.zeros(len(E)))[j] = (hi[dj, mj - 1] - pj) / uj
        for n in (30, 120): 
            r = np.full(j.sum(), 1e9); 
            for i in range(2, n + 1, 1): r = np.minimum(r, L[dj, np.maximum(mj - i, 0)])
            F.setdefault(f"low{n}", np.zeros(len(E)))[j] = (pj - r) / uj
        w = np.zeros(j.sum())
        for i in range(1, 11): w += H[dj, np.maximum(mj - i, 0)] - L[dj, np.maximum(mj - i, 0)]
        F.setdefault("bars10", np.zeros(len(E)))[j] = w / uj
    for c in ("k", "yd", "d5", "this", "oth", "wild", "lag", "h4", "f", "m", "g"): F[c] = E[c].values
    F["u"] = u[d] / W["o"][d]; F["wd"] = E.day.dt.weekday.values; F["r100"] = np.mod(P * 1., 100); F["r50"] = np.mod(P * 1., 50); F = np.stack([np.asarray(x, np.float32) for x in F.values()], 1); mo = outfollow(E, W, mk); np.savez(f"{TMP}/spikeml{'' if mk == 'NQ' else mk}.npz", F=F, V=V, Y=Y, V2=mo[0], Y2=mo[1]); E.to_pickle(f"{TMP}/spikeml{'' if mk == 'NQ' else mk}.pkl"); print(F.shape)
def fr2(X, s): return (X["h"], X["l"], X["c"], X["o"]) if s == 1 else (-X["l"], -X["h"], -X["c"], -X["o"])
def outfollow(E, W, mk="NQ"):                                                                      # go WITH the push: next minute's open
    V = np.zeros((len(E), 4, 5), np.float32); Y = np.zeros_like(V, bool)
    for s in (1, -1): j = np.flatnonzero(E.g.values == -s); H, L, C, O = fr2(W["X"], s); d, m = E.d.values[j], np.minimum(E.m.values[j] + 1, END - 2); a, b = outcomes(H, L, C, O, d, m, O[d, m], W["u"][d], False, mk); V[j], Y[j] = a, b
    return V, Y
def learn(a, t, how, mode):
    Q = np.load(f"{TMP}/spikeml.npz"); E = pd.read_pickle(f"{TMP}/spikeml.pkl"); F = Q["F"]; V, Y = (Q["V"], Q["Y"]) if how == "fade" else (Q["V2"], Q["Y2"]); v, y = V[:, a, t], Y[:, a, t]; yr = E.day.dt.year.values; g = np.random.default_rng(1)
    if mode == "shuffled":                                                                # outcomes from another day of the same quarter, nearest minute, same family and side
        z = E.assign(q=yr * 4 + E.day.dt.quarter, i=np.arange(len(E)), b=E.m // 30); p = np.arange(len(E))
        for _, i in z.groupby(["q", "f", "g", "b"]).i: p[i.values] = g.permutation(i.values)
        v, y = v[p], y[p]
    P = np.full(len(E), np.nan)
    for A, B in ((2018, 2019), (2020, 2021), (2022, 2023), (2024, 2024), (2025, 2026)):
        tr = np.flatnonzero(yr < A); te = np.flatnonzero((yr >= A) & (yr <= B)); s = g.choice(tr, min(250000, len(tr)), replace=False); P[te] = sum(HG(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=400, l2_regularization=30, early_stopping=False, max_features=.4, random_state=r).fit(F[s], y[s]).predict_proba(F[te])[:, 1] for r in (0, 1)) / 2
    k = np.isfinite(P); per = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); s = f"{how} {mode} stop {STP[a]} 1:{TGT[t]} | AUC " + " ".join(f"{auc(y[k & (per == b)], P[k & (per == b)]):.3f}" for b in range(3))
    prev = {b: np.quantile(P[k & (yr >= x) & (yr <= z)], 1) for b, x, z in ((0, 2018, 2019), (1, 2020, 2023), (2, 2023, 2026))}
    for want in (15, 40, 100):                                                            # surest, one per 30 minutes and side
        res = []
        for b in range(3):
            i = np.flatnonzero(k & (per == b)); nd = len(np.unique(E.d.values[i])) / 21; o = i[np.argsort(-P[i])][:int(want * nd * 12)]; key = E.d.values[o].astype(np.int64) * 10000 + (E.m.values[o] // 30) * 10 + (E.g.values[o] > 0); _, fst = np.unique(key, return_index=True); o = o[np.sort(fst)][:int(want * nd)]; dp = np.bincount(E.d.values[o], v[o]); dp = dp[np.unique(E.d.values[o])]; res.append(f"{y[o].mean():.0%} {v[o].mean():+.1f} t{dp.sum() / np.sqrt((dp ** 2).sum()):.1f}")
        s += f" | {want}/mo " + ", ".join(res)
    print(s, flush=True)
if __name__ == "__main__": a = sys.argv; feat(*a[2:3]) if a[1] == "feat" else learn(int(a[2]), int(a[3]), a[4], a[5])
