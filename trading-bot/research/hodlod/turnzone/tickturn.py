"""Order flow at the turn (MNQ ticks, 16 Dec 2025 - 11 Dec 2026, one-second bars with buyer / seller side).
Fixed before the results: event = price makes a new low (high) of the day, then first comes b sigma off it (b = .06 or .12), 07:00-15:00 NY. Held = the low is not passed by .02 sigma until 16:00. Trade = buy there, stop .02 sigma under the low, target 1R 2R 4R or 16:00, cost 1.45 points.
12 flow signs, top or bottom third, thirds set on the choosing months (16 Dec 2025 - Jul 2026). The best version per b by t of the trade is judged ONCE on Aug - Dec 2026, against random subsets and with the map's odds removed.
python tickturn.py events ; python tickturn.py -> tickturn.txt"""
from zones import *; from multiprocessing import Pool
CUTD = pd.Timestamp("2026-08-01"); FL = ["sell share into the low", "sell volume at the low", "net selling absorbed at the low", "volume climax", "flow divergence against the previous low", "buy share on the bounce", "bounce volume", "bounce speed", "largest seller at the low", "time spent at the low", "effort per point on the way down", "day's net flow"]
def work(a):
    s0, s1 = a; z = np.load(os.path.expanduser("~/edge-data/ticks/MNQ_flow_1s_0500.npz")); D = pd.to_datetime(z["day"][s0:s1], unit="D"); Z = {k: z[k][s0:s1] for k in ("h", "l", "c", "bv", "sv", "mx", "mxs")}; W = world("NQ"); out = []
    for i, day in enumerate(D):
        w = W["day"].get_indexer([day])[0]
        if w < 0: continue
        u = W["u"][w]; h, l, c = (pd.Series(Z[k][i].astype(float)) for k in "hlc"); c = c.ffill().bfill(); h = h.fillna(c).values; l = l.fillna(c).values; c = c.values; bv, sv, mx, mxs = (np.nan_to_num(Z[k][i].astype(float)) for k in ("bv", "sv", "mx", "mxs")); X = W["X"]; mc = c[59::60]; bc = X["c"][w, 660:660 + len(mc)]; off = np.median(mc - bc)
        if np.median(np.abs(mc - bc - off)) > 3: continue
        for sn in (-1, 1):
            g = -sn; H, L, C = (h, l, c) if g == 1 else (-l, -h, -c); tow, awy = (sv, bv) if g == 1 else (bv, sv); pre = (X["l"][w, :660].min() + off) if g == 1 else -(X["h"][w, :660].max() + off); V = tow + awy; cd = np.r_[0, np.cumsum(awy - tow)]; cv = np.r_[0, np.cumsum(V)]; ct = np.r_[0, np.cumsum(tow)]; big = np.where(mxs == -g, mx, 0)
            run = np.minimum(np.minimum.accumulate(L), pre); new = L < np.r_[pre, run[:-1]]; lows = np.flatnonzero(new)
            if not len(lows): continue
            for b in (.06, .12):
                j = 0; prev = None
                while j < len(lows):
                    t = lows[j]; nx = lows[lows > t]; lo = L[t]; end = nx[0] if len(nx) else len(L); r = np.flatnonzero(H[t + 1:end] >= lo + b * u)
                    if not len(r): j += 1; continue
                    e = t + 1 + r[0]; j = np.searchsorted(lows, e)
                    if 7200 <= e < 36000:
                        ent = max(lo + b * u, C[e]); stp = lo - .02 * u; R = ent - stp; a = np.flatnonzero(L[e + 1:] <= stp); a = a[0] if len(a) else 10**9; pn = {}
                        for k in (1, 2, 4, 9): q = np.flatnonzero(H[e + 1:] >= ent + k * R) if k < 9 else []; q = q[0] if len(q) else 10**9; pn[f"r{k}"] = (-R if a <= q and a < 10**9 else k * R if q < 10**9 else C[-1] - ent) - 1.45
                        a0 = max(t - 60, 0); base = (cv[t + 1] - cv[max(t - 1800, 0)]) / min(t + 1, 1800); leg = np.flatnonzero(H[max(t - 3600, 0):t] >= lo + .15 * u); ls = (max(t - 3600, 0) + leg[-1]) if len(leg) else max(t - 3600, 0); at = np.arange(max(t - 300, 0), e + 1); at = at[L[at] <= lo + .03 * u]
                        f = [(ct[t + 1] - ct[a0]) / max(cv[t + 1] - cv[a0], 1), tow[at].sum() / base / 60, (tow[at] - awy[at]).sum() / max(V[at].sum(), 1), (cv[min(t + 30, e) + 1] - cv[max(t - 30, 0)]) / (min(t + 30, e) + 1 - max(t - 30, 0)) / base, (cd[t] - prev) / base / 60 if prev is not None else np.nan, (cd[e + 1] - cd[t + 1] + cv[e + 1] - cv[t + 1]) / 2 / max(cv[e + 1] - cv[t + 1], 1), (cv[e + 1] - cv[t + 1]) / base / 60, -np.log(e - t), big[at].max() / max(np.median(mx[max(t - 1800, 0):t + 1]), 1), len(at), (cv[t + 1] - cv[ls]) / base / 60, cd[t + 1] / max(cv[t + 1], 1)]
                        mm = 660 + e // 60; lb = last(mm); rem = (W["den"][w, lb] / u); p = LV.prob(W["th"], b / rem, W["w"][w, lb]); out.append(dict(day=day, side=sn, b=b, sec=e, u=u, R=R, y=a == 10**9, p=float(p), pre=e < 16200, **dict(zip(FL, f)), **pn)); prev = cd[t]
    return out
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 else -9
if __name__ == "__main__":
    if sys.argv[1:] == ["events"]:
        with Pool(12) as p: E = pd.DataFrame(sum(p.map(work, [(k, min(k + 11, 256)) for k in range(0, 256, 11)]), []))
        E.to_pickle(f"{TMP}/tickturn.pkl"); print(len(E), E.day.nunique(), "days", E.groupby("b").size().to_dict()); sys.exit()
    E = pd.read_pickle(f"{TMP}/tickturn.pkl"); g = np.random.default_rng(2)
    for b in (.06, .12):
        q = E[E.b == b].reset_index(drop=True); A = (q.day < CUTD).values; print(f"\n=== bounce of {b} sigma ({b * q.u.median():.0f} points): {A.sum()} events to choose, {(~A).sum()} to judge. Held {q.y[A].mean():.0%} / {q.y[~A].mean():.0%}, map said {q.p[A].mean():.0%} / {q.p[~A].mean():.0%}"); print("   all events, no sign: " + ", ".join(f"{n} {q[c][A].mean():+.1f} / {q[c][~A].mean():+.1f}" for n, c in (("1R", "r1"), ("2R", "r2"), ("4R", "r4"), ("16:00", "r9"))) + " points"); res = []; Y = q.y - q.p
        for n in FL:
            x = q[n].values; lo, hi = np.nanquantile(x[A], [1 / 3, 2 / 3])
            for s, k in (("high", x >= hi), ("low", x <= lo)):
                ex = [(Y[k & z].mean() - Y[~k & z].mean()) for z in (A, ~A)]; tz = [ex[i] / np.sqrt(Y[k & z].var() / (k & z).sum() + Y[~k & z].var() / (~k & z).sum()) for i, z in enumerate((A, ~A))]; print(f"   {n:40} {s:4}: held {q.y[k & A].mean():.0%} / {q.y[k & ~A].mean():.0%}, beyond the map {ex[0] * 100:+.1f} (t {tz[0]:+.1f}) / {ex[1] * 100:+.1f} (t {tz[1]:+.1f}), 2R {q.r2[k & A].mean():+.1f} / {q.r2[k & ~A].mean():+.1f}")
                for c in ("r1", "r2", "r4", "r9"): res.append((tt((q[c] / q.u)[k & A]), n, s, c, k))
        res.sort(key=lambda r: -r[0]); print(f"   best on the choosing months, of {len(res)}; shuffled results give a best t this high in ", end=""); U = {c: (q[c] / q.u)[A].values for c in ("r1", "r2", "r4", "r9")}; mx = []
        for _ in range(500): pm = g.permutation(A.sum()); mx.append(max(tt(U[c][pm][k[A]]) for _, _, _, c, k in res))
        print(f"{np.mean(np.array(mx) >= res[0][0]):.0%}")
        for i, (t, n, s, c, k) in enumerate(res[:3]): v = q[c][k & ~A]; rd = np.array([g.choice(q[c][~A], len(v), replace=False).mean() for _ in range(2000)]); d = q[k & ~A].groupby("day")[c].sum(); print(f"   {'PICK ' if i == 0 else 'next '}{n} {s} | {c}: choose n {(k & A).sum()} {q[c][k & A].mean():+.1f} pts t {t:+.1f} | JUDGE n {len(v)} win {(v > 0).mean():.0%} {v.mean():+.1f} pts ${2 * v.mean():+.1f}, avg win {v[v > 0].mean():.0f} loss {v[v <= 0].mean():.0f}, t by day {tt(d):+.1f}, beats {np.mean(v.mean() > rd):.0%} of random events")
