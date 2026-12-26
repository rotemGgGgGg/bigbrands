"""Every bottom (top) tick candidate on 1-minute bars: a bar whose low is the lowest of at least 15 minutes and, within 10 minutes, a close above that bar's high. Buy the next open, stop one tick under the low.
Risk: NQ at most 40 points (ES 10), at most .25 sigma, at least .03 sigma. Results in R for targets 4, 6, 10 and 16:45, with everything known at the entry.   python ticks_build.py NQ -> BT_TMP/ticks_NQ.pkl"""
from zones import *; TKS = .25; MAXR = {"NQ": 40., "ES": 10.}; TG = (4, 6, 10, 99)
LV = ("day low", "yesterday low", "yesterday high", "yesterday NY low", "yesterday NY high", "yesterday close 16:00", "yesterday middle", "overnight low", "overnight high", "Asia low", "London low", "NY open", "18:00 open", "midnight open", "first 5 min low", "first 30 min low", "last week low", "5 day low", "VWAP", "VWAP -1", "VWAP -2", "round 100", "map line 50", "map line 80")
def build(m):
    W = world(m); X = W["X"]; u = W["u"]; day = W["day"]; n = len(u); d5, A = mats(m); ix = pd.DatetimeIndex(d5).get_indexer(day); V = A["v"][ix].astype(float); bs = pd.DataFrame(V).rolling(20, min_periods=10).mean().shift().values; RV = V / np.where(bs > 0, bs, np.nan); tp = ((A["h"] + A["l"] + A["c"]) / 3)[ix]; cv = np.cumsum(V, 1); cv = np.where(cv > 0, cv, np.nan); vw = np.cumsum(tp * V, 1) / cv; vs = np.sqrt(np.maximum(np.cumsum(tp ** 2 * V, 1) / cv - vw ** 2, 0))
    o2 = {"NQ": "ES", "ES": "NQ"}[m]; W2 = world(o2); j2 = pd.DatetimeIndex(W2["day"]).get_indexer(day); wk = (day.isocalendar().year * 100 + day.isocalendar().week).values; out = []; st100 = {"NQ": 100, "ES": 25}[m]
    for sn in (-1, 1):
        g = -sn; fr = lambda X: (X["h"], X["l"], X["c"], X["o"]) if g == 1 else (-X["l"], -X["h"], -X["c"], -X["o"]); H, L, C, O_ = (a.astype(np.float64) for a in fr(X)); H2, L2, C2, _ = fr(W2["X"]); dl, dh = L.min(1), H.max(1); rl, rh = L[:, 930:1320].min(1), H[:, 930:1320].max(1); wl = pd.Series(dl).groupby(wk).min(); wkl = wl.shift().reindex(wk).values; l5 = pd.Series(dl).rolling(5).min().shift().values; ln = {p: W["ln"][p, "dn" if sn == -1 else "up"] * g for p in (50, 80)}; pin, pout = (W["pl"], W["ph"]) if sn == -1 else (W["ph"], W["pl"])
        for i in np.flatnonzero((day >= pd.Timestamp("2012-07-01")) & np.isfinite(u) & (np.arange(n) >= 6)):
            h, l, c, o, U = H[i], L[i], C[i], O_[i], u[i]; hist = np.r_[L[i - 1], l]; look = np.zeros(M1, int)                # how many minutes back this low is the lowest, up to 300
            m15 = pd.Series(hist).rolling(15).min().values[M1 - 1:-1]; cand_ = np.flatnonzero((l < m15) & (np.arange(M1) >= 20) & (np.arange(M1) < 1285))
            ev = []
            for j in cand_:
                k = np.flatnonzero(c[j + 1:j + 11] > h[j]); q = np.flatnonzero(l[j + 1:j + 11] < l[j])
                if len(k) and (not len(q) or q[0] > k[0]): ev.append((j, j + 2 + k[0]))
            if not ev: continue
            J, En = np.array(ev).T; p = o[En]; stp = l[J] - TKS; R = p - stp; k = (R <= MAXR[m]) & (R <= .25 * U) & (R >= .03 * U) & (p < h.max() + 1); J, En, p, stp, R = J[k], En[k], p[k], stp[k], R[k]
            if not len(J): continue
            T_ = np.arange(END)[None]; live = T_ >= En[:, None]; ia = first(live & (l[None, :END] <= stp[:, None])); D = {}; mx = np.where(live & (T_ < ia[:, None]), h[None, :END], -1e18).max(1)
            for t in TG: ib = first(live & (h[None, :END] >= (p + t * R)[:, None] + TKS)) if t < 99 else np.full(len(J), 99999); ls = np.minimum(stp, np.where(ia < END, o[np.minimum(ia, END - 1)], stp)); ls = np.where(ia == En, stp, ls); D[f"r{t}"] = np.where((ia <= ib) & (ia < 99999), (ls - p) / R, np.where(ib < 99999, t, (c[END - 1] - p) / R))
            b = En // 5 - 1; run = np.minimum.accumulate(l); pr = np.r_[np.inf, run[:-1]]; lb = np.array([min((np.flatnonzero(hist[:M1 + j][::-1] < l[j])[:1].tolist() or [2000])[0], 2000) for j in J]); hi = np.maximum.accumulate(h)
            a_ = lambda f, t0: np.where(En >= t0, f, np.nan); lev = {"day low": np.where(J > 0, pr[J], np.nan), "yesterday low": dl[i - 1], "yesterday high": dh[i - 1], "yesterday NY low": rl[i - 1], "yesterday NY high": rh[i - 1], "yesterday close 16:00": C[i - 1, 1319], "yesterday middle": (dl[i - 1] + dh[i - 1]) / 2, "overnight low": a_(l[:930].min(), 930), "overnight high": a_(h[:930].max(), 930), "Asia low": a_(l[120:360].min(), 360), "London low": a_(l[480:660].min(), 660), "NY open": a_(o[930], 931), "18:00 open": o[0], "midnight open": a_(o[360], 361), "first 5 min low": a_(l[930:935].min(), 935), "first 30 min low": a_(l[930:960].min(), 960), "last week low": wkl[i], "5 day low": l5[i], "VWAP": vw[i, b] * g, "VWAP -1": vw[i, b] * g - vs[i, b], "VWAP -2": vw[i, b] * g - 2 * vs[i, b], "round 100": np.round(l[J] / st100) * st100, "map line 50": ln[50][i], "map line 80": ln[80][i]}
            Q = dict(m=m, xs=ia, d=i, day=day[i], sn=sn, j=J, e=En, u=U, R=R, risk=R / U, look=lb, wait=En - J, tail=(np.minimum(o[J], c[J]) - l[J]) / U, body=(h[J] - l[J]) / U, pin=pin[i, b], pout=pout[i, b], wild=W["w"][i, b], fromlow=(l[J] - run[En - 1]) / U, fromhigh=(hi[En - 1] - p) / U, rvj=RV[i, np.minimum(J // 5, b)], rv=RV[i, b], sig=W["sg"][i], y1=(o[0] - C[i - 1, 0]) / U, y5=(o[0] - C[i - 5, 0]) / U, dow=day[i].weekday(), mh=J % 60)
            for v in (5, 15, 30, 60, 240): Q[f"d{v}"] = (l[J] - np.r_[C[i - 1], c][M1 + J - v]) / U
            for k_, v in lev.items(): Q["L " + k_] = (l[J] - v) / U
            z = j2[i]
            if z >= 0: r2 = np.minimum.accumulate(L2[z]); Q["es from low"] = (np.array([L2[z, max(a - 2, 0):a + 3 if a + 3 <= e_ else e_].min() for a, e_ in zip(J, En)]) - np.array([L2[z, max(a - 60, 0):max(a - 2, 1)].min() for a in J])) / W2["u"][z]
            else: Q["es from low"] = np.nan
            out.append(pd.DataFrame({**Q, **D}))
    E = pd.concat(out, ignore_index=True); E["c"] = CO[m] / E.R; E.to_pickle(f"{TMP}/ticks_{m}.pkl"); return E
if __name__ == "__main__": E = build(sys.argv[1]); print(sys.argv[1], len(E), "candidates,", round(len(E) / E.d.nunique(), 1), "a day, median risk", round(E.R[E.day >= "2023-07-01"].median(), 1), "points since Jul 2023; hit 4R", round((E.r4 >= 4).mean(), 3), "net", round((E.r4 - E.c).mean(), 3), "R")
