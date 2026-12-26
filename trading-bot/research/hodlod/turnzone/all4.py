"""Where does a 1:4 trade win 35 % of the time? Every 5-minute mark 18:30-15:30, both sides, NQ 2016-2026, stops 10/15/20/30/40 points (never over .2 sigma), target 4 x the stop, out 16:45.
python all4.py build ; learn K (stop number) ; scan K"""
import sys; from freq import *
ST5 = (10, 15, 20, 30, 40); NS = S1 - S0
def outcomes(W, d, delay=0):                                                              # hit [stop, side, slot, day] 1 target 0 not, pts net, exit slot
    u = W["u"][d]; n = len(d); r = np.arange(n); Y = np.zeros((5, 2, NS, n), np.int8); V = np.zeros((5, 2, NS, n), np.float32); X = np.zeros((5, 2, NS, n), np.int16)
    for si, g in enumerate((1, -1)):
        H, L, C, O = (a[:, :END] for a in fr(W["X"], d, g))
        for t in range(S0, S1):
            e = t * 5 + delay; p = O[:, e][:, None]; up = np.maximum.accumulate(H[:, e:] - p, 1); dn = np.maximum.accumulate(p - L[:, e:], 1); T = up.shape[1]
            for k, s0 in enumerate(ST5):
                s = np.minimum(s0, .2 * u)[:, None]; ia = (dn < s).sum(1); ib = (up < 4 * s + .25).sum(1); w = ib < ia; i = np.minimum(ia, T - 1); gap = np.where(ia > 0, np.minimum(-s[:, 0], O[r, e + i] - p[:, 0]), -s[:, 0]); v = np.where(w, 4 * s[:, 0], np.where(ia == T, C[:, -1] - p[:, 0], gap)); Y[k, si, t - S0] = w; V[k, si, t - S0] = v - CO["NQ"]; X[k, si, t - S0] = (e + np.where(w, ib, ia)) // 5 + 1
    return Y, V, X
def features(W, d):                                                                       # {name: [side, slot, day]} known at the mark, seen from the trade's side (positive = with us)
    from zones import mats; F = {}; X = W["X"]; u = W["u"][d][:, None]; n = len(d); day = W["day"][d]; d5, A = mats("NQ"); ix = pd.DatetimeIndex(d5).get_indexer(W["day"]); Vv = A["v"][ix].astype(float); base = pd.DataFrame(Vv).rolling(20, min_periods=10).mean().shift().values; RV = np.nan_to_num(Vv / np.where(base > 0, base, np.nan), nan=1.)[d]; Vv = Vv[d]; W2 = world("ES"); j2 = pd.DatetimeIndex(W2["day"]).get_indexer(day); vx = pd.read_csv("../../loop/fred/VIXCLS.csv"); vx.columns = ["day", "v"]; vx["day"] = pd.to_datetime(vx.day); vx["v"] = pd.to_numeric(vx.v, errors="coerce"); vx = vx.dropna(); vx["c"] = vx.v.pct_change(); vx["day"] += pd.Timedelta(days=1); vi = pd.merge_asof(pd.DataFrame(dict(day=day)), vx, on="day")
    dh, dl, dc, do = X["h"].max(1), X["l"].min(1), X["c"][:, END - 1], X["o"][:, 0]; sl = np.arange(S0, S1)
    def put(name, a, b): F.setdefault(name, np.zeros((2, NS, n), np.float32)); F[name][0], F[name][1] = a[:, sl - 1].T, b[:, sl - 1].T
    for si, g in enumerate((1, -1)):
        H, L, C, O = fr(X, d, g); c5 = C[:, 4::5]; o5 = O[:, ::5]; l5 = L.reshape(n, 276, 5).min(2); h5 = H.reshape(n, 276, 5).max(2); Z = {}; lag = lambda a, k: np.c_[np.repeat(a[:, :1], k, 1), a[:, :-k]]
        for k in (1, 3, 6, 12, 24, 48, 96): Z[f"move {k * 5}m"] = (c5 - lag(c5, k)) / u
        for k in (6, 24): rmn = pd.DataFrame(l5.T).rolling(k, min_periods=1).min().values.T; rmx = pd.DataFrame(h5.T).rolling(k, min_periods=1).max().values.T; Z[f"above {k * 5}m low"] = (c5 - rmn) / u; Z[f"below {k * 5}m high"] = (rmx - c5) / u; Z[f"swept {k * 5}m low"] = ((l5 <= rmn) & (c5 > lag(rmn, 1))) * 1.
        lo, hi = np.minimum.accumulate(l5, 1), np.maximum.accumulate(h5, 1); Z["above day low"] = (c5 - lo) / u; Z["below day high"] = (hi - c5) / u; Z["range so far"] = (hi - lo) / u; Z["body last bar"] = (c5 - o5) / u; Z["tail last bar"] = (np.minimum(c5, o5) - l5) / u; Z["bar size"] = (h5 - l5) / u
        cv = np.cumsum(Vv, 1); tp = (l5 + h5 + c5) / 3; vw = np.where(cv > 0, np.cumsum(tp * Vv, 1) / np.maximum(cv, 1), c5); Z["over VWAP"] = (c5 - vw) / u; Z["from 18:00 open"] = (c5 - O[:, :1]) / u; Z["from midnight"] = np.where(np.arange(276) >= 72, c5 - O[:, 360:361], 0) / u; Z["from 09:30"] = np.where(np.arange(276) >= 186, c5 - O[:, 930:931], 0) / u
        sg = np.sign(c5 - o5); st = np.zeros_like(c5)
        for t in range(1, 276): st[:, t] = np.where(sg[:, t] == sg[:, t - 1], st[:, t - 1] + sg[:, t], sg[:, t])
        Z["bars in a row"] = st; Z["signed volume 30m"] = pd.DataFrame((np.sign(c5 - o5) * RV).T).rolling(6, min_periods=1).sum().values.T; pd_ = lambda a: (a[d - 1] * g)[:, None]; pl, ph = (pd_(dl), pd_(dh)) if g == 1 else (pd_(dh), pd_(dl)); Z["over yesterday low"] = (c5 - pl) / u; Z["under yesterday high"] = (ph - c5) / u; Z["from yesterday close"] = (c5 - pd_(dc)) / u; Z["yesterday move"] = np.repeat((pd_(dc) - pd_(do)) / u, 276, 1); Z["5 day move"] = np.repeat((pd_(dc) - (do[np.maximum(d - 5, 0)] * g)[:, None]) / u, 276, 1); Z["20 day move"] = np.repeat((pd_(dc) - (do[np.maximum(d - 20, 0)] * g)[:, None]) / u, 276, 1)
        Z["swept yesterday low"] = ((lo < pl) & (c5 > pl)) * 1.; on = np.minimum.accumulate(np.where(np.arange(276) < 186, l5, 1e9), 1); Z["over overnight low"] = (c5 - on) / u; Z["this end in"] = W["pl" if g == 1 else "ph"][d]; Z["other end in"] = W["ph" if g == 1 else "pl"][d]; rd = 100.; Z["over round 100"] = np.mod(c5, rd) / rd
        ok = j2 >= 0; jj = np.maximum(j2, 0); H2, L2, C2, O2 = fr(W2["X"], jj, g); c2 = C2[:, 4::5]; u2 = W2["u"][jj][:, None]; lo2 = np.minimum.accumulate(L2.reshape(n, 276, 5).min(2), 1)
        for k in (1, 6, 24): Z[f"ES move {k * 5}m less NQ"] = np.where(ok[:, None], (c2 - lag(c2, k)) / u2 - (c5 - lag(c5, k)) / u, 0)
        Z["ES above its low less NQ"] = np.where(ok[:, None], (c2 - lo2) / u2 - (c5 - lo) / u, 0)
        Z["volume last bar"] = RV; Z["volume 30m"] = pd.DataFrame(RV.T).rolling(6, min_periods=1).mean().values.T; a5 = pd.DataFrame((h5 - l5).T).rolling(12, min_periods=1).mean().values.T; Z["bar size 1h"] = a5 / u; Z["squeeze 1h/4h"] = a5 / np.maximum(pd.DataFrame((h5 - l5).T).rolling(48, min_periods=1).mean().values.T, 1e-6); Z["wild"] = W["w"][d]; rp = lambda v: np.repeat(np.asarray(v, float)[:, None], 276, 1); Z["sigma"] = rp(W["sg"][d]); Z["VIX"] = rp(vi.v); Z["VIX change"] = rp(vi.c); Z["weekday"] = rp(day.weekday); Z["day of month"] = rp(day.day); Z["side"] = rp(np.full(n, g)); Z["time"] = np.repeat(np.arange(276)[None], n, 0) + 1.; Z["yesterday range"] = rp((dh - dl)[d - 1] / u[:, 0]); Z["points sigma"] = np.repeat(u, 276, 1)
        for k, v in Z.items(): F.setdefault(k, np.zeros((2, NS, n), np.float32))[si] = np.nan_to_num(v)[:, sl - 1].T
    return F
def lst(Y, V, X, M, i0, nmax=99):                                                         # M [side, slot, day] take while flat -> list of trades (day idx, slot, side)
    n = M.shape[2]; free = np.zeros(n, int); c = np.zeros(n, int); T = []
    for t in np.flatnonzero(M.any((0, 2))):
        for s in (0, 1): j = np.flatnonzero(M[s, t] & (free <= t + S0) & (c < nmax)); T.append(np.c_[j, np.full(len(j), t), np.full(len(j), s)]); free[j] = X[i0, s, t, j]; c[j] += 1
    return np.concatenate(T) if T else np.zeros((0, 3), int)
if __name__ == "__main__":
    W = world("NQ"); d = days(W); D = W["day"][d]; yr = D.year.values
    if sys.argv[1] == "build":
        Y, V, X = outcomes(W, d); F = features(W, d); np.savez(f"{TMP}/a4o.npz", Y=Y, V=V, X=X); np.save(f"{TMP}/a4f.npy", np.stack(list(F.values()))); pd.to_pickle(list(F), f"{TMP}/a4n.pkl"); print(len(F), "features", Y.shape)
        for k, s in enumerate(ST5): print(f"stop {s}: any moment, 1:4 reached " + " | ".join(f"{a}-{b} {Y[k][:, :, (yr >= a) & (yr <= b)].mean():.1%} {V[k][:, :, (yr >= a) & (yr <= b)].mean():+.2f} pts" for a, b in ((2016, 2019), (2020, 2022), (2023, 2026))))
    if sys.argv[1] == "learn":
        from sklearn.ensemble import HistGradientBoostingClassifier as HG
        k = int(sys.argv[2]); Q = np.load(f"{TMP}/a4o.npz"); Y, V, X = Q["Y"], Q["V"], Q["X"]; F = np.load(f"{TMP}/a4f.npy", mmap_mode="r"); g = np.random.default_rng(k); P = np.full(Y[k].shape, np.nan, np.float32)
        for a, b in ((2019, 2020), (2021, 2022), (2023, 2024), (2025, 2026)):
            tr = np.flatnonzero(yr < a); te = np.flatnonzero((yr >= a) & (yr <= b)); xa = np.asarray(F[:, :, :, tr]).reshape(len(F), -1).T; ya = Y[k][:, :, tr].ravel(); q = g.choice(len(ya), min(400000, len(ya)), replace=False); xb = np.asarray(F[:, :, :, te]).reshape(len(F), -1).T
            P[:, :, te] = sum(HG(max_iter=120, learning_rate=.05, max_leaf_nodes=10, min_samples_leaf=1500, l2_regularization=50, early_stopping=False, max_features=.4, random_state=r).fit(xa[q], ya[q]).predict_proba(xb)[:, 1] for r in (0, 1)).reshape(2, NS, -1) / 2
        np.save(f"{TMP}/a4p_{k}.npy", P); from sklearn.metrics import roc_auc_score as auc; o = f"stop {ST5[k]}: AUC " + " ".join(f"{y} {auc(Y[k][:, :, yr == y].ravel(), P[:, :, yr == y].ravel()):.3f}" for y in range(2019, 2027)) + "\n"
        for want in (15, 25, 40, 80, 120):                                                # most sure moments, cut found so that this many trades a month come out in each two-year block
            res = []
            for a, b in ((2019, 2020), (2021, 2022), (2023, 2024), (2025, 2026)):
                te = np.flatnonzero((yr >= a) & (yr <= b)); p = P[:, :, te]; lo, hi = 0., 1.
                for _ in range(14): c = (lo + hi) / 2; T = lst(None, None, X[:, :, :, te], p >= c, k); (lo, hi) = (c, hi) if len(T) / len(te) * 21 > want else (lo, c)
                T = lst(None, None, X[:, :, :, te], p >= hi, k); y = Y[k][:, :, te][T[:, 2], T[:, 1], T[:, 0]]; v = V[k][:, :, te][T[:, 2], T[:, 1], T[:, 0]]; res.append(f"{a}-{b}: 1:4 reached {y.mean():.0%} (said {p[T[:, 2], T[:, 1], T[:, 0]].mean():.0%}) {v.mean():+.1f} pts")
            o += f"   {want:3} a month | " + " | ".join(res) + "\n"
        print(o)
