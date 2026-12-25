"""B: the zone is drawn only AFTER the bounce. Every 15 minutes 03:00-15:00: is the low (high) already in? Machine on many features against the map's odds, learned on earlier years only. First moment a day it says 70 / 80 / 90 %: how often does the zone hold to 17:00, how much is left, and what does buying pay (stop just under the zone).   python smart_turn.py -> smart_turn.txt"""
from zones import *; from sklearn.ensemble import HistGradientBoostingClassifier as HG; from sklearn.linear_model import LogisticRegression as LR; from sklearn.metrics import roc_auc_score as auc; from concurrent.futures import ThreadPoolExecutor as TP
G = np.arange(540, 1261, 15)
def rows(m, mk):
    W = world(m); S, A, _ = frame(m); vv = A["v"][S.index.get_indexer(W["day"])]; vr = pd.DataFrame(np.add.reduceat(vv, np.arange(0, N, 3), 1)); vr = (vr / vr.rolling(20).mean().shift()).values; u = W["u"]; n = len(u); out = []
    for sn in (-1, 1):
        g = -sn; H, L = (W["X"]["h"], W["X"]["l"]) if g == 1 else (-W["X"]["l"], -W["X"]["h"]); C, O_ = W["X"]["c"] * g, W["X"]["o"] * g; run = np.minimum.accumulate(L, 1); hr = np.maximum.accumulate(H, 1); fin = run[:, -1]; pdl, pdh = np.r_[np.nan, L.min(1)[:-1]], np.r_[np.nan, H.max(1)[:-1]]; P = W["pl"] if sn == -1 else W["ph"]; cs = np.cumsum(C, 1)
        for m0 in G:
            c = C[:, m0 - 1]; lo_ = run[:, m0 - 1]; hi = hr[:, m0 - 1]; f = dict(lp=np.log(P[:, m0 // 5 - 1].clip(.01, .99) / (1 - P[:, m0 // 5 - 1].clip(.01, .99))), dist=(c - lo_) / u, min=np.full(n, m0), age=m0 - 1 - L[:, :m0].argmin(1), wild=W["w"][:, m0 // 5 - 1], k=(O_[:, 0] - lo_) / u, top=(hi - c) / u, avg=(c - cs[:, m0 - 1] / m0) / u, avg2=(c - (cs[:, m0 - 1] - cs[:, m0 - 121]) / 120) / u, pl=(lo_ - pdl) / u, ph=(hi - pdh) / u, yday=np.r_[np.nan, (C[1:, 0] - C[:-1, 0]) / u[1:]], y5=np.r_[np.full(5, np.nan), (C[5:, 0] - C[:-5, 0]) / u[5:]], sig=W["sg"], dow=W["day"].weekday.values, side=np.full(n, sn), hiage=m0 - 1 - H[:, :m0].argmax(1), vol=vr[:, m0 // 15 - 1], volx=vr[np.arange(n), np.minimum(L[:, :m0].argmin(1) // 15, 91)], retest=(L[:, m0 - 60:m0].min(1) - lo_) / u)
            for t in (15, 30, 60, 120, 240): f[f"v{t}"] = (c - C[:, m0 - 1 - t]) / u
            ent = O_[:, m0]; stop = lo_ - .03 * u; r = ent - stop; idx = slice(m0, END); a = first(L[:, idx] <= stop[:, None]); e = C[:, END - 1] - ent; D = {}
            for R in (1, 2, 99): b = first(H[:, idx] >= (ent + R * r)[:, None]) if R < 99 else np.full(n, 99999); D[f"t{R}"] = np.where((a <= b) & (a < 99999), -r, np.where(b < 99999, R * r, e)) - CO[m]
            out.append(pd.DataFrame(dict(**f, **D, y=fin >= lo_, y1=fin >= lo_ - .1 * u, r=r, u=u, d=np.arange(n), day=W["day"], mk=mk, up=(H[:, m0:END].max(1) - ent) / u)))
    E = pd.concat(out, ignore_index=True); return E[(E.day >= "2012-07-01")]
if __name__ == "__main__":
    ms = ("NQ", "ES", "GOLD")
    with TP(3) as p: E = pd.concat(p.map(rows, ms, (0, 1, 2)), ignore_index=True)
    F = [c for c in E.columns if c not in ("t1", "t2", "t99", "y", "y1", "r", "u", "d", "day", "up")]; X = E[F].replace([np.inf, -np.inf], np.nan).values.astype(np.float32); y = E.y.values; yr = E.day.dt.year.values
    def fit(t): a, b = yr < t, yr == t; g = HG(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=800, l2_regularization=20).fit(X[a], y[a]); l = LR().fit(X[a][:, :1], y[a]); return t, g.predict_proba(X[b])[:, 1], l.predict_proba(X[b][:, :1])[:, 1]
    E["g"] = np.nan; E["b"] = np.nan
    with TP(4) as p:
        for t, g, l in p.map(fit, range(2016, 2027)): E.loc[yr == t, "g"] = g; E.loc[yr == t, "b"] = l
    E.to_pickle(f"{TMP}/turn.pkl")
    for i, m in enumerate(ms):
        for n, a, b in (("2016-19", "2016", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("2023-26", "2023-07-01", "2027")):
            q = E[(E.mk == i) & (E.day >= a) & (E.day < b)]; print(f"{m} {n}: AUC map {auc(q.y, q.b):.4f}, machine {auc(q.y, q.g):.4f}; error map {((q.y - q.b) ** 2).mean():.4f}, machine {((q.y - q.g) ** 2).mean():.4f}")
            for c, cn in (("b", "map"), ("g", "machine")):
                for th in (.6, .7, .8, .9):
                    r = q[q[c] >= th].sort_values("min").groupby(["d", "side"]).head(1); s = "; ".join(f"{k} {v.mean():+.1f} (win {(v > 0).mean():.0%}, t {v.div(r.u).mean() / v.div(r.u).std() * len(v) ** .5:+.1f})" for k, v in (("1R", r.t1), ("2R", r.t2), ("close", r.t99))); print(f"    {cn:7} {th:.0%}+: {len(r):4d} zones ({len(r) / q.groupby(['d', 'side']).ngroups:.0%} of sides), median {((r['min'].median() // 60) + 18) % 24:.0f}:{r['min'].median() % 60:02.0f}, price {(r.dist).median():.2f} s away, held exactly {r.y.mean():.0%}, with .1 spare {r.y1.mean():.0%} | buy: {s}")
