"""The weak lead of spikeseq.py, done fairly: pay in R learned on NQ + ES, earlier years only, new model every year, several seeds averaged; real order, threshold from earlier scores. Shuffled twins.
python spikebag.py STOP TARGET real|SEED"""
from spikeseq import *; from sklearn.ensemble import HistGradientBoostingRegressor as HR
def main2(a, t, mode):
    A = []
    for mk in ("NQ", "ES"):
        x = "" if mk == "NQ" else mk; Q = np.load(f"{TMP}/spikeml{x}.npz"); E = pd.read_pickle(f"{TMP}/spikeml{x}.pkl"); W = world(mk); s = np.minimum(STP[a] / (4 if mk == "ES" else 1), .2 * W["u"][E.d.values]); v = Q["V"][:, a, t].copy(); y = Q["Y"][:, a, t].copy(); yr = E.day.dt.year.values; ex = exits(E, W, a, t) if mk == "NQ" else None
        if mode != "real":
            g = np.random.default_rng(int(mode)); p = np.arange(len(E)); z = E.assign(q=yr * 4 + E.day.dt.quarter, b=E.m // 30, i=p)
            for _, i in z.groupby(["q", "f", "g", "b"]).i: p[i.values] = g.permutation(i.values)
            v, y = v[p], y[p]; ex = np.maximum(ex[p] - E.m.values[p] + E.m.values, E.m.values) if ex is not None else None
        A.append((E, Q["F"], v, y, (v + CO[mk]) / s, yr, ex))
    E, F, v, y, R, yr, ex = A[0]; f2, r2, y2 = A[1][1], A[1][4], A[1][5]; P = np.full(len(E), np.nan); SD = int(os.environ.get("BAGSEED", 0)); rg = np.random.default_rng(5 + SD)
    for Y0 in range(2018, 2027):
        X = np.concatenate([F[yr < Y0], f2[y2 < Y0]]); T = np.concatenate([R[yr < Y0], r2[y2 < Y0]]); te = yr == Y0; P[te] = 0
        for sd in range(4): s = rg.choice(len(X), min(120000, len(X)), replace=False); P[te] += HR(max_iter=120, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=800, l2_regularization=50, early_stopping=False, max_features=.3, random_state=sd + 100 * SD).fit(X[s], T[s]).predict(F[te]) / 4
    np.save(f"{TMP}/spikeB_{a}_{t}_{mode}{'_' + str(SD) if SD else ''}.npy", P); per = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); out = f"{mode} stop {STP[a]} 1:{TGT[t]}"
    for qt in (.8, .9, .95, .98):
        thr = np.full(len(E), np.inf)
        for Y0 in range(2019, 2027): pv = P[(yr < Y0) & (yr >= Y0 - 2) & np.isfinite(P)]; thr[yr == Y0] = np.quantile(pv, qt)
        T = seq(E, P >= thr, ex); r = []
        for b in range(3): i = T[per[T] == b]; nd = len(np.unique(E.d.values[(per == b) & (yr >= 2019)])) / 21; dp = pd.Series(v[i]).groupby(E.d.values[i]).sum(); r.append(f"{len(i) / nd:.0f}/mo {y[i].mean():.0%} {v[i].mean():+.1f} t{dp.sum() / np.sqrt((dp ** 2).sum()):.1f}" if len(i) > 5 else "-")
        dp = pd.Series(v[T]).groupby(E.d.values[T]).sum(); out += f"\n   top {1 - qt:.0%}: " + " | ".join(r) + f" | all t{dp.sum() / np.sqrt((dp ** 2).sum()):.2f}"
    print(out, flush=True)
if __name__ == "__main__": main2(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
