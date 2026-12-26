"""Is the day's low (high) already in? Asked every 5 minutes 09:00-15:30 (every 30 from 03:00). in = the day never goes more than .1 sigma beyond it until 16:45.
Old map (its odds, time, side, recalibrated) against a machine that also sees: tests of the low that held, age, volume at the low, VWAP, the other end, speed, the other market. Learned on earlier years only.
First moment a day and side passes 70 / 80 / 90 %: how often right, how far price already is, when, and buying there with the stop under the zone.   python isin.py NQ -> isin_NQ.txt"""
from zones import *; from sklearn.ensemble import HistGradientBoostingClassifier as HG; from sklearn.metrics import roc_auc_score as auc
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
SL = list(range(540, 900, 30)) + list(range(900, 1291, 5)); Z = .1; EX = {"t.1": .1, "t.2": .2, "close": 99}
def build(m):
    W = world(m); u = W["u"]; day = W["day"]; X = W["X"]; n = len(u); d5, A = mats(m); ix = pd.DatetimeIndex(d5).get_indexer(day); V = A["v"][ix].astype(float); base = pd.DataFrame(V).rolling(20, min_periods=10).mean().shift().values; RV = V / np.where(base > 0, base, np.nan); tp = (A["h"][ix] + A["l"][ix] + A["c"][ix]) / 3; cv = np.cumsum(V, 1); VW = np.where(cv > 0, np.cumsum(tp * V, 1) / np.where(cv > 0, cv, 1), np.nan); CR = np.cumsum(np.nan_to_num(RV), 1)
    o2 = {"NQ": "ES", "ES": "NQ"}.get(m); W2 = world(o2) if o2 else None; j2 = pd.DatetimeIndex(W2["day"]).get_indexer(day) if o2 else None; ok = np.flatnonzero((day >= pd.Timestamp("2012-07-01")) & np.isfinite(u) & (np.arange(n) >= 6)); out = []
    for sn in (-1, 1):
        g = -sn
        def fr(X): return (X["h"], X["l"], X["c"], X["o"]) if g == 1 else (-X["l"], -X["h"], -X["c"], -X["o"])
        def ext(L): r = np.minimum.accumulate(L, 1); nw = np.c_[np.ones(len(L), bool), L[:, 1:] < r[:, :-1]]; return r, np.maximum.accumulate(np.where(nw, np.arange(L.shape[1])[None], 0), 1)
        H, L, C, O_ = fr(X); run, la = ext(L); rh, lh = ext(-H); L5 = L.reshape(n, 276, 5).min(2); vw = VW * g
        if o2: H2, L2, C2, _ = fr(W2["X"]); r2, a2 = ext(L2); u2 = W2["u"]
        for e in SL:
            q = ok; U = u[q]; lo = run[q, e - 1]; al = la[q, e - 1]; c = C[q, e - 1]; b = e // 5; px = O_[q, e]; bars = np.arange(b)[None]; near = (L5[q, :b] <= (lo + .06 * U)[:, None]) & (bars > (al // 5)[:, None] + 2); tests = (near & ~np.c_[np.zeros(len(q), bool), near[:, :-1]]).sum(1); st = np.maximum((px - lo) / U + Z, .05)
            fin = L[q, e:END].min(1); P = px[:, None]; f = np.maximum.accumulate((H[q, e:END] - P) / U[:, None], 1); a = np.maximum.accumulate((P - L[q, e:END]) / U[:, None], 1); T_ = f.shape[1]; ia = (a < st[:, None]).sum(1); cl = (C[q, END - 1] - px) / U; D = {}
            for k, t in EX.items(): ib = (f < t).sum(1) if t < 99 else np.full(len(q), T_ + 1); D[k] = np.where((ia <= ib) & (ia < T_), -st, np.where(ib < T_, t, cl))
            Q = dict(d=q, day=day[q], sn=sn, e=e, u=U, st=st, y=(fin >= lo - Z * U) * 1, p=(W["pl"] if sn == -1 else W["ph"])[q, b - 1], ds=(c - lo) / U, age=e - 1 - al, tests=tests, last=(b - 1 - np.where(near.any(1), b - 1 - near[:, ::-1].argmax(1), al // 5)), oth=(-rh[q, e - 1] - c) / U, oage=e - 1 - lh[q, e - 1], wild=W["w"][q, b - 1], tlow=al, k=(O_[q, 0] - lo) / U, kny=(c - O_[q, 930]) / U if e > 930 else np.nan, nylo=(L[q, 930:e].min(1) - lo) / U if e > 930 else np.nan, vwap=(c - vw[q, b - 1]) / U, rvlow=RV[q, al // 5], rvol=(CR[q, b - 1] - CR[q, max(b - 7, 0)]) / 6, dow=day.weekday.values[q], sig=W["sg"][q], y1=(O_[q, 0] - C[q - 1, 0]) / U, y5=(O_[q, 0] - C[q - 5, 0]) / U)
            for v in (10, 30, 60, 180): Q[f"v{v}"] = (c - C[q, max(e - 1 - v, 0)]) / U
            if o2: g2 = j2[q]; h = g2 >= 0; Q["ds2"] = np.where(h, (C2[g2, e - 1] - r2[g2, e - 1]) / u2[g2], np.nan); Q["age2"] = np.where(h, e - 1 - a2[g2, e - 1], np.nan); Q["v30b"] = np.where(h, (C2[g2, e - 1] - C2[g2, e - 31]) / u2[g2], np.nan)
            out.append(pd.DataFrame({**Q, **D}))
    E = pd.concat(out, ignore_index=True); E["c"] = CO[m] / E.u; return E
if __name__ == "__main__":
    m = sys.argv[1]; E = build(m); yr = E.day.dt.year.values; no = {"d", "day", "u", "y", "st", "c", *EX}; FA = [c for c in E if c not in no]; S = {"old map": ["p", "e", "sn"], "new machine": FA}; H = {}
    for n, F in S.items():
        X = E[F].replace([np.inf, -np.inf], np.nan).values.astype(np.float32); h = np.full(len(E), np.nan)
        for t in range(2016, 2027, 2): a, b = yr < t, (yr == t) | (yr == t + 1); h[b] = HG(max_iter=100, learning_rate=.06, max_leaf_nodes=12, min_samples_leaf=3000, l2_regularization=50, early_stopping=False, random_state=1).fit(X[a], E.y.values[a]).predict_proba(X[b])[:, 1]
        H[n] = h; E[n] = h
    E = E.sort_values("e", kind="stable"); E.to_pickle(f"{TMP}/isin_{m}.pkl"); PP = (("2016-19", "2016", "2020-01-01"),) + PER[1:]; print(f"=== {m}  AUC old map / new machine: " + " | ".join(f"{n} {auc(r.y, r['old map']):.3f} / {auc(r.y, r['new machine']):.3f}" for n, a, b in PP for r in [E[(E.day >= a) & (E.day < b)]]))
    for th in (.7, .8, .9):
        for k in S:
            r = E[E[k] >= th]; r = r[~r.duplicated(["d", "sn"])]; print(f"\n  {k} says {th:.0%}+")
            for n, a, b in PP:
                z = r[(r.day >= a) & (r.day < b)]; days = E[(E.day >= a) & (E.day < b)].d.nunique() * 2; t = z.e.median()
                print(f"    {n} on {len(z) / days:.0%} of day-sides, right {z.y.mean():.0%}, price {z.ds.median():.2f} sigma = {(z.ds * z.u).median():.0f} pts off the end, {int(t // 60 + 18) % 24}:{int(t % 60):02d} | buy: " + ", ".join(f"{x} win {((z[x] - z.c) > 0).mean():.0%} {((z[x] - z.c) * z.u).mean():+.1f} (t {tt(z[x] - z.c):+.1f})" for x in EX))
