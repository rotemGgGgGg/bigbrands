"""spikeml.py's entries taken in real order: threshold from EARLIER years' scores only, first order that fills while flat, one position at a time, exit known from the minute path.
python spikeseq.py STOP TARGET real|shuffled"""
from spikeml import *
def exits(E, W, a, t):
    X = W["X"]; out = np.zeros(len(E), int)
    for s in (1, -1):
        H, L, C, O = fr2(X, s); J = np.flatnonzero(E.g.values == s)
        for b in range(0, len(J), 4000): j = J[b:b + 4000]; d, m = E.d.values[j], E.m.values[j]; P = (E.P.values[j] * s)[:, None]; sp = np.minimum(STP[a], .2 * W["u"][d])[:, None]; x = np.arange(END)[None]; A = (P - L[d][:, :END] >= sp) & (x >= m[:, None]); B = (H[d][:, :END] - P >= TGT[t] * sp + TK) & (x > m[:, None]) if TGT[t] < 99 else np.zeros_like(A); Z = A | B; out[j] = np.where(Z.any(1), Z.argmax(1), END)
    return out
def seq(E, ok, ex):                                                                       # indexes taken; same minute: the price reached first fills first
    i = np.flatnonzero(ok); o = i[np.lexsort((-(E.P.values * E.g.values)[i], E.m.values[i], E.d.values[i]))]; d, m = E.d.values, E.m.values; T = []; pd_, free = -1, 0
    for q in o:
        if d[q] != pd_: pd_, free = d[q], 0
        if m[q] > free: T.append(q); free = ex[q]
    return np.array(T, int)
def main(a, t, mode):
    Q = np.load(f"{TMP}/spikeml.npz"); E = pd.read_pickle(f"{TMP}/spikeml.pkl"); F, v, y = Q["F"], Q["V"][:, a, t], Q["Y"][:, a, t]; yr = E.day.dt.year.values; g = np.random.default_rng(1); ex = exits(E, world("NQ"), a, t)
    if mode == "shuffled":
        p = np.arange(len(E)); z = E.assign(q=yr * 4 + E.day.dt.quarter, b=E.m // 30, i=p)
        for _, i in z.groupby(["q", "f", "g", "b"]).i: p[i.values] = g.permutation(i.values)
        v, y = v[p], y[p]; ex = np.maximum(ex[p] - E.m.values[p] + E.m.values, E.m.values)
    fit = lambda tr, X: sum(HG(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=400, l2_regularization=30, early_stopping=False, max_features=.4, random_state=r).fit(F[tr], y[tr]).predict_proba(X)[:, 1] for r in (0, 1)) / 2
    P = np.full(len(E), np.nan); 
    for A, B in ((2018, 2019), (2020, 2021), (2022, 2023), (2024, 2024), (2025, 2026)): tr = np.flatnonzero(yr < A); te = np.flatnonzero((yr >= A) & (yr <= B)); s = g.choice(tr, min(200000, len(tr)), replace=False); P[te] = fit(s, F[te])
    np.save(f"{TMP}/spikeP_{a}_{t}_{mode}.npy", P); per = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); out = f"{mode} stop {STP[a]} 1:{TGT[t]}"
    for qt in (0, .8, .9, .95, .98, .99):
        thr = np.full(len(E), np.inf)
        for Y0 in range(2019, 2027): pv = P[(yr < Y0) & (yr >= Y0 - 2) & np.isfinite(P)]; thr[yr == Y0] = np.quantile(pv, qt) if qt else -1
        T = seq(E, P >= thr, ex); r = []
        for b in range(3): i = T[per[T] == b]; nd = len(np.unique(E.d.values[(per == b) & (yr >= 2019)])) / 21; dp = pd.Series(v[i]).groupby(E.d.values[i]).sum(); r.append(f"{len(i) / nd:.0f}/mo {y[i].mean():.0%} {v[i].mean():+.1f} t{dp.sum() / np.sqrt((dp ** 2).sum()):.1f}") if len(i) > 5 else r.append("-")
        out += f"\n   top {1 - qt:.0%}: " + " | ".join(r)
    print(out, flush=True)
if __name__ == "__main__": main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
