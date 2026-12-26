"""Hold the same entries for days instead of closing at 16:45. NQ, stop 40, target 1:4 / 1:10 / 1:20 / none, up to 0 (same day) / 3 / 5 / 10 more days; "be" = carried only when 2R ahead at the day's end, stop to entry.
The price file jumps when it changes contract (about +1 % at 19:00 or 20:00, four times a year): here the jump is taken out. python swing.py -> swing.txt"""
import os, sys; from zones import *
def rolls(W):
    X = W["X"]; o, c = X["o"].astype(float), X["c"].astype(float); P = np.c_[np.r_[np.nan, c[:-1, -1]], c[:, :-1]]; J = o - P; d = W["day"]; q = d.year * 4 + d.quarter; out = []
    for k in np.unique(q):
        i = np.flatnonzero((q == k) & (d.month % 3 == 0) & (d.day >= 9) & (d.day <= 21)); b = [(J[a, m] / P[a, m], a, m) for a in i for m in (60, 120)] + [(J[a, 0] / P[a, 0], a, 0) for a in i if d[a] == pd.Timestamp("2024-06-20")]
        if b and max(b)[0] > .0015: _, a, m = max(b); out.append((a, m, J[a, m]))
    return out
def main():
    W = world("NQ"); A, ty, _ = pd.read_pickle(f"{TMP}/n5E.pkl"); X = W["X"]; RL = rolls(W); print("contract changes taken out:", len(RL), "| median jump", round(np.median([r[2] for r in RL])), "points")
    N = X["o"].shape[0]; off = np.zeros(N * M1)
    for a, m, j in RL: off[a * M1 + m:] += j
    off = off.reshape(N, M1); O, H, L, C = ((X[k].astype(float) - off) for k in "ohlc"); A = A.iloc[::3].reset_index(drop=True); d, m, g, lim = A.d.values, A.m.values, A.g.values, A.lim.values; p = A.P.values - off[d, m]; st = np.floor(np.minimum(40, .2 * W["u"][d]) * 4) / 4; n = len(A); HD = (0, 3, 5, 10); TG = (4, 10, 20, 999); R = {}
    for be in (0, 1):
        for tg in TG:
            v = np.full(n, np.nan); lv = np.full(n, -1.); live = np.ones(n, bool)
            for h in range(max(HD) + 1):
                for s in (1, -1):
                    i = np.flatnonzero(live & (g == s) & (d + h < N))
                    for b in range(0, len(i), 4000):
                        j = i[b:b + 4000]; dd = d[j] + h; e = lambda a: (a[dd] - p[j][:, None]) * s / st[j][:, None]
                        hh, ll, oo = (e(H), e(L), e(O)) if s == 1 else (e(L), e(H), e(O)); 
                        if h == 0: f = np.arange(M1)[None] < m[j][:, None]; hh[f] = -999; ll[f] = 999; r = np.flatnonzero(lim[j]); hh[r, m[j][r]] = -999
                        a = ll <= lv[j][:, None]; u = hh >= tg + TK / st[j][:, None]; ia = np.where(a.any(1), a.argmax(1), 9999); ib = np.where(u.any(1), u.argmax(1), 9999); r = np.arange(len(j)); w = ib < ia; l = (ia < 9999) & ~w; x = np.where(l, np.minimum(lv[j], np.where((h > 0) | (ia > m[j]), oo[r, np.minimum(ia, M1 - 1)], 9)), np.where(w, tg, np.nan)); q = w | l; v[j[q]] = x[q]; live[j[q]] = False
                cl = np.where(d + h < N, (C[np.minimum(d + h, N - 1), END - 1] - p) * g / st, np.nan)
                if be and h == 0: q = live & (cl < 2); v[q] = cl[q]; live[q] = False; lv[live] = 0
                if h in HD: R[be, tg, h] = np.where(live, cl, v) * st - CO["NQ"]
    day = A.day; per = np.where(day < C0, 0, np.where(day < C1, 1, 2)); wk = (d // 5); keep = d + 10 < N; T = ty; cl = A.ty.values == T.index("clock"); rows = []
    for (be, tg, h), v in R.items():
        if be and h == 0: continue
        for s in (1, -1):
            for t in range(len(T)):
                k = keep & (g == s) & (A.ty.values == t); r = [be, tg, h, s, T[t]]
                for q in range(3): z = k & (per == q); x = v[z] / st[z]; r += [z.sum(), v[z].mean(), (v[z] > 0).mean(), ct(x, wk[z] - wk.min())]
                rows.append(r)
    D = pd.DataFrame(rows, columns=["be", "tg", "days", "side", "type"] + [f"{a}{q}" for q in range(3) for a in ("n", "pts", "hit", "t")]); D.to_pickle(f"{TMP}/swing.pkl"); f = lambda r: " | ".join(f"{r[f'pts{q}']:+6.1f} pts {r[f'hit{q}']:4.0%} t {r[f't{q}']:+.1f}" for q in range(3))
    print("\nany time of day (every 30 minutes, no idea at all): 2016-19 | 2020-Jun 23 | Jul 23-26")
    for r in D[D.type == "clock"].to_dict("records"): print(f"  {'be ' if r['be'] else 'all'} target {r['tg']:>3} +{r['days']:>2} days {'long ' if r['side'] > 0 else 'short'} {f(r)}")
    b = D[D.type == "clock"].set_index(["be", "tg", "days", "side"])[["pts0", "pts1", "pts2"]]; E = D[D.type != "clock"].join(b, on=["be", "tg", "days", "side"], rsuffix="b"); E["x0"], E["x1"], E["x2"] = (E[f"pts{q}"] - E[f"pts{q}b"] for q in range(3)); E["e"] = E[["t0", "t1"]].min(axis=1); E["ex"] = E[["x0", "x1"]].min(axis=1)
    for nm, key in (("best 15 by the weaker early period", "e"), ("best 15 by what they add over any-time entries, early", "ex")):
        q = E[E.days > 0].nlargest(15, key); print(f"\n{nm}: judge mean {q.pts2.mean():+.1f}, over any-time {q.x2.mean():+.1f}, positive over any-time {np.mean(q.x2 > 0):.0%}")
        for r in q.to_dict("records"): print(f"  {'be ' if r['be'] else 'all'} {r['tg']:>3} +{r['days']:>2}d {'long ' if r['side'] > 0 else 'short'} {r['type']:<26} {f(r)} | over any-time {r['x2']:+.1f}")
if __name__ == "__main__": main()
