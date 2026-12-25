"""Which level is where the day turns? A level counts when price reaches it as a NEW low (high) of the day. Held = the day never goes more than w beyond it, so the day's low (high) is inside the zone.
Every level is compared with random levels .07-.35 sigma away on the same day and side, and with the map's own odds for that minute.   python zones.py NQ -> zones_NQ.txt, events in BT_TMP"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mapedge"))
from eng import *; CO["GOLD"] = .5
W_ = (.1, .2, .3); STEP = {"NQ": 100, "ES": 25, "GOLD": 10}
def levels(W, m, sn):
    """seen from the side: sn=-1 looks for the low. Prices are returned times -sn, so 'down' is always toward the level. -> {name: (price per day, valid from minute)}, matrices H L C in the same frame"""
    X = W["X"]; g = -sn; H, L = (X["h"], X["l"]) if g == 1 else (-X["l"], -X["h"]); C, O_ = X["c"] * g, X["o"] * g; n = len(H); sh = lambda a, k=1: np.r_[np.full(k, np.nan), a[:-k]]; roll = lambda a, k, f: getattr(pd.Series(a).rolling(k), f)().shift().values
    dl, dh = L.min(1), H.max(1); rl, rh = L[:, 930:1320].min(1), H[:, 930:1320].max(1); u = W["u"]; V = {}; day = W["day"]; wk = pd.Series(np.arange(n), index=day).groupby([day.isocalendar().year.values, day.isocalendar().week.values]).ngroup().values
    V["yesterday's far end"] = sh(dl), 0; V["yesterday's near end"] = sh(dh), 0; V["yesterday NY session far end"] = sh(rl), 0; V["yesterday NY session near end"] = sh(rh), 0; V["yesterday's middle"] = sh((dl + dh) / 2), 0; V["yesterday 16:00 close"] = sh(C[:, 1319]), 0
    V["2 days"] = roll(dl, 2, "min"), 0; V["5 days"] = roll(dl, 5, "min"), 0; V["20 days"] = roll(dl, 20, "min"), 0; w = pd.DataFrame(dict(w=wk, l=dl, h=dh)).groupby("w").agg(l=("l", "min"), h=("h", "max")).shift(); V["last week's far end"] = w.l.reindex(wk).values, 0; V["last week's near end"] = w.h.reindex(wk).values, 0
    q = np.full((3, n), np.nan)                                                           # yesterday's time profile: most traded price and 70 % area
    for i in range(1, n):
        c = C[i - 1]; b = .04 * u[i - 1]; k, ct = np.unique(np.floor(c / b), return_counts=True); f = np.zeros(int(k[-1] - k[0]) + 1); f[(k - k[0]).astype(int)] = ct; p = f.argmax(); a = e = p; s = f[p]
        while s < .7 * len(c):
            x = f[a - 1] if a > 0 else -1; y = f[e + 1] if e < len(f) - 1 else -1
            if x >= y: a -= 1; s += x
            else: e += 1; s += y
        q[:, i] = (k[0] + p + .5) * b, (k[0] + a) * b, (k[0] + e + 1) * b
    V["yesterday's busiest price"], V["yesterday's value far edge"], V["yesterday's value near edge"] = (q[0], 0), (q[1], 0), (q[2], 0)
    V["Asia end 20-00"] = L[:, 120:360].min(1), 360; V["London end 02-05"] = L[:, 480:660].min(1), 660; V["overnight end 18:00-09:30"] = L[:, :930].min(1), 930; r5, R5 = L[:, 930:935].min(1), H[:, 930:935].max(1); r30, R30 = L[:, 930:960].min(1), H[:, 930:960].max(1); V["first 30 minutes end"] = r30, 960
    V["first 30 minutes + half"] = r30 - .5 * (R30 - r30), 960; V["first 30 minutes + full"] = r30 - (R30 - r30), 960; r60, R60 = L[:, 930:990].min(1), H[:, 930:990].max(1); V["first hour + half"] = r60 - .5 * (R60 - r60), 990; V["first hour + full"] = r60 - (R60 - r60), 990
    a, A = L[:, 120:360].min(1), H[:, 120:360].max(1); V["Asia + full range"] = a - (A - a), 360; V["Asia + two ranges"] = a - 2 * (A - a), 360
    for p in (50, 64, 80, 88): V[f"map line {p}"] = W["ln"][p, "dn" if sn == -1 else "up"] * g, 0
    st = STEP[m] * 4; V["round number (big)"] = np.floor((O_[:, 0] - .3 * u) / st) * st, 0
    adr = roll(dh - dl, 20, "mean"); fr = {p: pd.Series((dh - dl) / u).rolling(750, min_periods=400).quantile(p / 100).shift().values * u for p in (50, 64, 80, 88)}; hr = np.maximum.accumulate(H, 1); hr = np.c_[H[:, :1], hr[:, :-1]]
    V["average day range from the other end"] = hr - adr[:, None], 1
    for p in fr: V[f"range forecast {p} from the other end"] = hr - fr[p][:, None], 1
    return V, H, L, C, O_
def touch(P, vf, H, L, run, u):                                                           # first minute it is reached as a new extreme
    Q = P if P.ndim == 2 else P[:, None]; j = np.arange(M1)[None]; k = (L <= Q) & (run >= Q) & (j >= max(vf, 60)) & (j < 1290); m = first(k); ok = m < 99999; return np.flatnonzero(ok), m[ok]
def feats(W, sn, d, m, lv, H, L, C, run, hr):
    u = W["u"][d]; l = last(m); r = np.arange(len(d)); pc = C[d, m - 1]; f = {}; z0 = 1 / (np.sqrt(np.clip((W["den"][d, l] / u) ** 2, 1e-4, 1))); f["wild"] = W["w"][d, l]; f["rem"] = 1 / z0
    for w in W_: f[f"p{w}"] = LV.prob(W["th"], w * z0, f["wild"])
    f["min"] = m; f["k"] = (C[d, 0] - lv) / u; f["oth"] = (hr[d, m] - lv) / u
    for t in (5, 15, 60, 240): f[f"v{t}"] = (C[d, np.maximum(m - t, 0)] - lv) / u
    f["yday"] = ((C[d - 1, -1] - C[d - 1, 0]) / u); f["y5"] = (C[np.maximum(d - 5, 0), 0] - C[d, 0]) / u; f["gap"] = (C[d, 0] - C[d, np.minimum(930, m - 1)]) / u; f["sig"] = W["sg"][d]; f["age"] = m - np.array([L[a, :b].argmin() for a, b in zip(d, m)]); f["over"] = (run[d, m] - lv) / u; f["dow"] = W["day"].weekday.values[d]; f["side"] = np.full(len(d), sn); return f
def events(W, m, seed=4, npl=4):
    g = np.random.default_rng(seed); out = []; u = W["u"]
    for sn in (-1, 1):
        V, H, L, C, O_ = levels(W, m, sn); run = np.minimum.accumulate(L, 1); run = np.c_[np.full(len(L), np.inf), run[:, :-1]]; run[:, 0] = O_[:, 0]; hr = np.maximum.accumulate(H, 1); hr = np.c_[H[:, :1], hr[:, :-1]]; near = np.stack([v[0] for v in V.values() if v[1] == 0], 1)                                      # only levels known at 18:00
        dayl = L[:, :END].min(1); suf = np.minimum.accumulate(L[:, ::-1], 1)[:, ::-1]
        for n, (P, vf) in V.items():
            for j in range(npl + 1):
                off = 0. if j == 0 else g.uniform(.07, .35, len(L)) * g.choice([-1, 1], len(L)); Q = P + (off * u if np.ndim(off) and P.ndim == 1 else (off * u)[:, None] if np.ndim(off) else 0); d, t = touch(Q, vf, H, L, run, u); k = d > 20; d, t = d[k], t[k]; lv = Q[d, t] if Q.ndim == 2 else Q[d]; lv = np.minimum(lv, O_[d, t]); k = W["day"][d] >= pd.Timestamp("2012-07-01"); d, t, lv = d[k], t[k], lv[k]
                f = feats(W, sn, d, t, lv, H, L, C, run, hr); deep = (lv - suf[d, t]) / u[d]; f["conf"] = (np.abs(near[d] - lv[:, None]) < .06 * u[d][:, None]).sum(1); f.update(name=n, plc=j, d=d, lv=lv, deep=deep, day=W["day"][d], u=u[d])
                D = {}; HH, LL = H[d][:, :END], L[d][:, :END]; idx = np.arange(END)[None]; aft = idx > t[:, None]; at = idx >= t[:, None]; cl = (C[d, END - 1] - lv) / u[d]
                for w in W_:
                    a = first(at & (LL <= (lv - w * u[d])[:, None]))
                    for R in (1, 2, 3): b = first(aft & (HH >= (lv + R * w * u[d])[:, None])); D[f"g{w}_{R}"] = np.where((a <= b) & (a < 99999), -w, np.where(b < 99999, R * w, cl))
                    D[f"g{w}_9"] = np.where(a < 99999, -w, cl)
                out.append(pd.DataFrame({**f, **D}))
    E = pd.concat(out, ignore_index=True)
    for w in W_: E[f"y{w}"] = E.deep <= w
    return E
PER = (("2012-19", "2012-07-01", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("2023-26", "2023-07-01", "2027-01-01"))
def ct(x, d): s = np.bincount(d, x); return s.sum() / max(np.sqrt((s ** 2).sum()), 1e-9)
if __name__ == "__main__":
    m = sys.argv[1]; W = world(m); E = events(W, m); E.to_pickle(f"{TMP}/zones_{m}.pkl"); w = .2; print(f"=== {m}: zone .2 sigma ({.2 * np.median(E.u[E.day >= '2023-07-01']):.0f} points now). held % | same for random levels nearby | extra beyond the map's odds, level minus random (t)")
    P0 = E[E.plc > 0]; print("  map odds for random levels, says -> really: " + ", ".join(f"{q.p.mean():.0%}->{q.y.mean():.0%}" for _, q in pd.DataFrame(dict(p=P0["p0.2"], y=P0["y0.2"])).groupby(pd.qcut(P0["p0.2"], 6))))
    for n in E.name.unique():
        s = f"  {n:40}"
        for _, a, b in PER:
            q = E[(E.name == n) & (E.day >= a) & (E.day < b)]; A, B = q[q.plc == 0], q[q.plc > 0]; ra, rb = A["y0.2"] - A["p0.2"], B["y0.2"] - B["p0.2"]; x = ra.mean() - rb.mean(); se = np.sqrt(ra.var() / max(len(A), 1) + rb.var() / max(len(B), 1) * 3); s += f" | n {len(A):4d} {A['y0.2'].mean():4.0%} {B['y0.2'].mean():4.0%} {x * 100:+5.1f} ({x / se:+.1f})"
        print(s)
