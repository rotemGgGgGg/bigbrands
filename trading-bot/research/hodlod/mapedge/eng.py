"""Engine: minute matrices on the map's days, lines, live odds per 5 minutes, trades, table of random entries."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "daymap"))
from core import *; import live as LV; from scipy.stats import norm
M1 = 1380; END = 1365; CO = {"NQ": 1.45, "ES": .88}; TK = .25; C0, C1 = pd.Timestamp("2020-01-01"), pd.Timestamp("2023-07-01"); INF = 1e9
def world(m):
    f = f"{TMP}/mapedge_{m}.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    S, A, sg, B, rem, wild, D, tr = LV.build(m); th = LV.fitp(D, wild, tr); r = np.diff(np.log(np.c_[S.o, A["c"]]), axis=1)
    v = r[tr] ** 2 / sg[tr, None] ** 2; v = np.minimum(v, np.quantile(v, .999)).mean(0); done = np.cumsum(v) / v.sum(); rem = np.clip(1 - done, 1e-4, 1); s2 = sg[:, None] ** 2; w = np.sqrt((np.cumsum(r ** 2, 1) + .05 * s2) / (s2 * (done + .05)))
    d = load1(m); mn = np.asarray((d.index.hour * 60 + d.index.minute - 1080) % 1440); k = mn < M1; d, mn = d[k], mn[k]; q = S.index.get_indexer((d.index + pd.Timedelta(hours=6)).normalize()); k = q >= 0; X = {c: np.full((len(S), M1), np.nan, np.float32) for c in "ohlc"}
    for c in X: X[c][q[k], mn[k]] = d[c].values[k]
    c = pd.DataFrame(X["c"]).ffill(axis=1).bfill(axis=1).values.astype(np.float32); pc = np.c_[S.o.values, c[:, :-1]].astype(np.float32); miss = np.isnan(X["c"])
    for x in "ohl": X[x] = np.where(miss, pc, X[x])
    X["c"] = np.where(miss, pc, c); o = S.o.values; u = o * sg; H_, L_ = np.maximum.accumulate(A["h"], 1), np.minimum.accumulate(A["l"], 1); den = u[:, None] * np.sqrt(rem); pr = lambda ds: LV.prob(th, ds, w).astype(np.float32)
    ln = {(p, s): (o * (1 + (1 if s == "up" else -1) * (S[s] / sg).rolling(750, min_periods=400).quantile(p / 100).shift().values * sg)) for p in (50, 64, 80, 88) for s in ("up", "dn")}
    W = dict(day=S.index, o=o, u=u, X=X, ph=pr((H_ - A["c"]) / den), pl=pr((A["c"] - L_) / den), H5=H_, L5=L_, c5=A["c"], ln=ln, th=th, w=w, den=den, sg=sg); pd.to_pickle(W, f); return W
def last(m): return np.maximum(m // 5 - 1, 0)                                             # last finished 5-minute bar before minute m
def first(M): return np.where(M.any(1), M.argmax(1), 99999)
def side(W, sn): X = W["X"]; return (X["o"], X["h"], X["l"], X["c"]) if sn == 1 else (-X["o"], -X["l"], -X["h"], -X["c"])      # seen from the trade's side: up = good
def e_break(W, p, how, lo, hi, d0=C0):                                                    # -> list of day, minute, side, price, kind(0 stop order, 1 market at open, 2 limit)
    out = []; ok = np.flatnonzero(W["day"] >= d0)
    for sn, s in ((1, "up"), (-1, "dn")):
        O_, H, L, C = side(W, sn); ln = W["ln"][p, s] * sn; q = ok[np.isfinite(ln[ok])]; l = ln[q]
        if how == "touch": m = first(H[q] >= l[:, None]); k = (m >= lo) & (m < hi) & (m > 0); q, m, l = q[k], m[k], l[k]; px = np.maximum(l, O_[q, m]); kd = 0
        else: m = (first(W["c5"][q] * sn >= l[:, None]) + 1) * 5; k = (m >= lo) & (m < hi); q, m = q[k], m[k]; px = O_[q, m]; kd = 1
        out.append(np.stack([q, m, np.full(len(q), sn), px * sn, np.full(len(q), kd)], 1))
    return np.concatenate(out).astype(float)
def e_fade(W, thr, start, x, latch, d0=C0, stop_new=1350):
    out = []; ok = np.flatnonzero(W["day"] >= d0); u = W["u"][ok]
    for sn in (-1, 1):                                                                    # sell at the high, buy at the low
        O_, H, L, C = side(W, -sn); E = (W["H5"] if sn == -1 else -W["L5"])[ok]; P = (W["ph"] if sn == -1 else W["pl"])[ok]; c = W["c5"][ok] * -sn; lim = E - x * u[:, None]; good = (P >= thr) & (c < lim); good[:, :start // 5 - 1] = False; lim1 = np.repeat(lim, 5, 1); g = np.repeat(good, 5, 1); lim1 = np.c_[np.full((len(ok), 5), INF), lim1[:, :-5]]; g = np.c_[np.zeros((len(ok), 5), bool), g[:, :-5]]
        if latch: f = first(good); has = f < 999; t0 = (f + 1) * 5; lv = np.where(has, lim[np.arange(len(ok)), np.minimum(f, N - 1)], INF); lim1 = np.broadcast_to(lv[:, None], H[ok].shape); g = np.arange(M1)[None] >= t0[:, None]
        m = first(g & (H[ok] >= lim1 + TK)); k = m < stop_new; q, m = ok[k], m[k]; px = np.maximum(np.asarray(lim1)[k, m], O_[q, m]); out.append(np.stack([q, m, np.full(len(q), sn), px * -sn, np.full(len(q), 2)], 1))
    return np.concatenate(out).astype(float)
def e_pull(W, cut, d0=C0, until=1200):
    out = []; ok = np.flatnonzero(W["day"] >= d0)
    for sn, s in ((1, "up"), (-1, "dn")):
        O_, H, L, C = side(W, sn); ln = W["ln"][88, s] * sn; q = ok[np.isfinite(ln[ok])]; l = ln[q]; t = first(H[q] >= l[:, None]); a = first(H[q] >= (l + .1 * W["u"][q])[:, None]); g = np.arange(M1)[None] > a[:, None]; m = first(g & (L[q] <= l[:, None] - TK)); k = (t < cut) & (m < until); q, m, l = q[k], m[k], l[k]; px = np.minimum(l, O_[q, m]); out.append(np.stack([q, m, np.full(len(q), sn), px * sn, np.full(len(q), 2)], 1))
    return np.concatenate(out).astype(float)
def paths(W, E):                                                                          # favourable / adverse move from the entry in u, from the entry minute on
    d, m, sn, px, kd = E[:, 0].astype(int), E[:, 1].astype(int), E[:, 2], E[:, 3], E[:, 4]; X = W["X"]; T = END; s = sn[:, None]; h, l, c, o = (X[k][d][:, :T] for k in "hlco"); P = px[:, None]; u = W["u"][d][:, None]
    fav = np.where(s > 0, h - P, P - l) / u; adv = np.where(s > 0, P - l, h - P) / u; j = np.arange(T)[None]; dead = j < m[:, None]; fav[dead] = -INF; adv[dead] = -INF; r = np.arange(len(E)); mv = (c[r, m] - o[r, m]) * sn; clo = -(c[r, m] - px) * sn / u[:, 0]
    k = (kd == 0) & (mv > 0) & ((o[r, m] - px) * sn < 0); adv[r[k], m[k]] = clo[k]; k = kd == 2; fav[r[k], m[k]] = -INF; return fav, adv, (c[:, -1] - px) * sn / u[:, 0]
def pay(P, st, tg):                                                                       # gross, in u
    fav, adv, e = P; a = first(adv >= st); b = first(fav >= tg * st) if tg < 99 else np.full(len(e), 99999); return np.where((a <= b) & (a < 99999), -st, np.where(b < 99999, tg * st, e)), np.minimum(np.minimum(a, b), END - 1)
def table(W, combos, d0=C0):                                                              # gross outcome in u of a market entry at the open of every 5 minutes: [combo][side][day, slot]
    ok = np.flatnonzero(W["day"] >= d0); out = np.full((len(combos), 2, len(ok), 272), np.nan, np.float32); sts = sorted({c[0] for c in combos}); tgs = sorted({round(c[0] * c[1], 6) for c in combos if c[1] < 99})
    for i, sn in enumerate((1, -1)):
        O_, H, L, C = (z[ok].astype(np.float32) / W["u"][ok, None].astype(np.float32) for z in side(W, sn))
        for j in range(272):
            m = j * 5; P = O_[:, m:m + 1]; F = np.maximum.accumulate(H[:, m:END] - P, 1); D = np.maximum.accumulate(P - L[:, m:END], 1); n = F.shape[1]; e = C[:, END - 1] - P[:, 0]; a = {s: (D < s).sum(1) for s in sts}; b = {t: (F < t).sum(1) for t in tgs}
            for ci, (s, t) in enumerate(combos): tt = round(s * t, 6); bb = b[tt] if t < 99 else np.full(len(e), n + 1); aa = a[s]; out[ci, i, :, j] = np.where((aa <= bb) & (aa < n), -s, np.where(bb < n, tt, e))
    return ok, out
CL = 100
