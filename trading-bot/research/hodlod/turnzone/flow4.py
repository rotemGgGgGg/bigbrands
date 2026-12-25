"""Order flow of the last year (MNQ, 1-second bars, 256 days): does bid / ask volume push 1:4 to 35 %? Every minute 09:35-15:00, both sides, stops 10-40, out 16:00. Learned on four fifths of the days, tested on the fifth left out (days in blocks). Against the same machine with price only.   python flow4.py K"""
import sys, os; import numpy as np, pandas as pd; from sklearn.ensemble import HistGradientBoostingClassifier as HG; from sklearn.metrics import roc_auc_score as auc
k = int(sys.argv[1]); s = (10, 15, 20, 30, 40)[k]; F = np.load(os.path.expanduser("~/edge-data/ticks/MNQ_flow_1s_0500.npz"), allow_pickle=True); o, h, l, c = (pd.DataFrame(F[x].astype(float)).T.ffill().bfill().T.values for x in "ohlc"); bv, sv, cn, mx, ms = (np.nan_to_num(F[x].astype(float)) for x in ("bv", "sv", "n", "mx", "mxs")); n, T = o.shape; good = np.isfinite(c).all(1) & (cn[:, 16200:].sum(1) > 50000); idx = np.flatnonzero(good); E = np.arange(16200 + 300, 16200 + 330 * 60 + 1, 60); cs = lambda a: np.c_[np.zeros(n), np.cumsum(a, 1)]; Cd, Cv, Cn = cs(bv - sv), cs(bv + sv), cs(cn); big = np.where(mx >= np.quantile(mx[mx > 0], .99), mx * np.sign(ms) if np.unique(np.sign(ms)).size > 1 else 0, 0); Cb = cs(big); PX, FL, Y, V, G, X, D = [], [], [], [], [], [], []
for e in E:
    R = E[-1] + 3600; w = lambda C, t: (C[:, e] - C[:, max(e - t, 0)]); rng = (h[:, e - 3600:e].max(1) - l[:, e - 3600:e].min(1)); p = o[:, e]; hi, lo = h[:, 9000:e].max(1), l[:, 9000:e].min(1)
    for g in (1, -1):
        P = [g * (c[:, e - 1] - c[:, e - 1 - t]) / rng for t in (30, 60, 180, 300, 900, 1800, 3600)] + [g * (c[:, e - 1] - (lo if g == 1 else hi)) / rng, g * ((hi if g == 1 else lo) - c[:, e - 1]) / rng, rng, np.full(n, e), np.full(n, g)] + [(h[:, e - t:e].max(1) - l[:, e - t:e].min(1)) / rng for t in (60, 300, 900)]
        A = [g * w(Cd, t) / np.maximum(w(Cv, t), 1) for t in (10, 30, 60, 180, 300, 900, 1800, 3600)] + [w(Cv, t) / t / np.maximum(w(Cv, 3600) / 3600, 1e-9) for t in (10, 60, 300)] + [w(Cn, 60) / np.maximum(w(Cv, 60), 1)] + [g * w(Cb, t) / np.maximum(w(Cv, t), 1) for t in (60, 300, 1800)] + [g * w(Cd, t) / np.maximum(w(Cv, t), 1) - 3 * g * (c[:, e - 1] - c[:, e - 1 - t]) / rng for t in (60, 300, 900)]
        a, b = (h, l) if g == 1 else (-l, -h); mxu = np.maximum.accumulate(a[:, e:R] - g * p[:, None], 1); mxd = np.maximum.accumulate(g * p[:, None] - b[:, e:R], 1); ib = (mxu < 4 * s + .25).sum(1); ia = (mxd < s).sum(1); y = ib < ia; v = np.where(y, 4 * s, np.where(ia < mxd.shape[1], -s, g * (c[:, R - 1] - p))) - 1.45
        PX.append(np.stack(P, 1)[idx]); FL.append(np.stack(A, 1)[idx]); Y.append(y[idx]); V.append(v[idx]); X.append(e + np.minimum(ia, ib)[idx]); G.append(np.full(len(idx), e)); D.append(np.arange(len(idx)))
PX, FL, Y, V, G, X, D = (np.concatenate(z) for z in (PX, FL, Y, V, G, X, D)); f = D * 5 // len(idx); r = f"stop {s}: {len(idx)} days, any minute 1:4 reached {Y.mean():.1%}, side of big trades known: {np.unique(np.sign(ms)).size > 1}"
for nm, A in (("price only", PX), ("price + flow", np.c_[PX, FL]), ("flow only", FL)):
    p = np.zeros(len(Y))
    for q in range(5): te = f == q; p[te] = np.mean([HG(max_iter=80, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=800, l2_regularization=50, max_features=.4, early_stopping=False, random_state=z).fit(A[~te], Y[~te]).predict_proba(A[te])[:, 1] for z in (0, 1)], 0)
    r += f"\n   {nm:13} AUC {np.mean([auc(Y[f == q], p[f == q]) for q in range(5)]):.3f} (by fifth " + " ".join(f"{auc(Y[f == q], p[f == q]):.2f}" for q in range(5)) + ")"
    for want in (15, 40, 100):
        lo_, hi_ = 0., 1.
        for _ in range(12):
            cut = (lo_ + hi_) / 2; j = np.flatnonzero(p >= cut); j = j[np.lexsort((-p[j], G[j]))]; fr = {}; t = []
            for i in j:
                if fr.get(D[i], 0) <= G[i]: t.append(i); fr[D[i]] = X[i] + 1
            (lo_, hi_) = (cut, hi_) if len(t) / len(idx) * 21 > want else (lo_, cut)
            if len(t) / len(idx) * 21 <= want: keep = t
        r += f" | {want}/month: {Y[keep].mean():.0%}, {V[keep].mean():+.1f} pts"
print(r)
