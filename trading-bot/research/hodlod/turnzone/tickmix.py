"""All 12 flow signs together (ranked, logistic), learned Dec 2025 - Jul 2026, judged Aug - Dec 2026.   python tickmix.py -> tickmix.txt"""
from tickturn import *; from sklearn.linear_model import LogisticRegression as LR; from sklearn.metrics import roc_auc_score as auc
E = pd.read_pickle(f"{TMP}/tickturn.pkl"); g = np.random.default_rng(3)
for b in (.06, .12):
    q = E[E.b == b].reset_index(drop=True); A = (q.day < CUTD).values; lp = np.log(q.p / (1 - q.p)).values[:, None]; X = np.stack([np.searchsorted(np.sort(q[n][A].dropna().values), q[n].fillna(q[n][A].median())) / A.sum() - .5 for n in FL], 1); fit = lambda Z: LR(C=.3).fit(Z[A], q.y[A]).predict_proba(Z)[:, 1]; m, a = fit(lp), fit(np.c_[lp, X]); dd = q.day[~A].unique(); idx = {d: np.flatnonzero((q.day == d).values) for d in dd}; bo = []
    for _ in range(1000): k = np.concatenate([idx[d] for d in g.choice(dd, len(dd))]); bo.append(auc(q.y[k], a[k]) - auc(q.y[k], m[k]))
    print(f"bounce {b}: AUC judge, map {auc(q.y[~A], m[~A]):.3f}, with flow {auc(q.y[~A], a[~A]):.3f}, difference 90% range {np.percentile(bo, 5):+.3f} to {np.percentile(bo, 95):+.3f}")
    for s in (.2, .1): c = np.quantile(a[A], 1 - s); k = (a >= c) & ~A; print(f"   top {s:.0%}: n {k.sum()}, said {a[k].mean():.0%}, held {q.y[k].mean():.0%}, " + ", ".join(f"{n} {q[r][k].mean():+.1f} pts (win {(q[r][k] > 0).mean():.0%}, t by day {tt(q[k].groupby('day')[r].sum()):+.1f})" for n, r in (("1R", "r1"), ("2R", "r2"), ("4R", "r4"), ("16:00", "r9"))))
