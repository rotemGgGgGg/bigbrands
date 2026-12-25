"""The map learns the PAYOFF: every 5 minutes with a fresh low / high, what does buying there bring before costs (stop under the low, to 16:45 or 4R)? Learned on earlier years only, pooled NQ + ES (+ gold), then takes the first moment a day and side whose expected net gain passes the bar.
Also the three states that were positive in all periods in when.py: against random entries (same minute, side, stop, other days of the quarter), on the other markets, and next-door settings.   python aim.py -> aim.txt"""
from when import *; from sklearn.ensemble import HistGradientBoostingRegressor as HR; from concurrent.futures import ThreadPoolExecutor as TP
ms = ("NQ", "ES", "GOLD")
if not os.path.exists(f"{TMP}/when_GOLD.pkl"): rows("GOLD")
E = pd.concat([pd.read_pickle(f"{TMP}/when_{m}.pkl").assign(mk=i) for i, m in enumerate(ms)], ignore_index=True); E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); yr = E.day.dt.year.values; E["ny"] = (E.kind == "NY") * 1; FS = ["e", "ds", "age", "k", "k18", "oth", "wild", "p", "dayl", "dow", "sig", "y1", "y5", "v5", "v15", "v30", "v60", "v240", "sn", "ny", "st", "mk"]; X = E[FS].replace([np.inf, -np.inf], np.nan).values.astype(np.float32)
def fit(a_):
    t, c = a_; y = E[c].clip(-1, 2).values; a, b = yr < t, yr == t; return a_, b, HR(max_iter=80, learning_rate=.04, max_leaf_nodes=8, min_samples_leaf=4000, l2_regularization=100).fit(X[a], y[a]).predict(X[b])
for c in ("g4", "g99"): E["h" + c] = np.nan
with TP(4) as p:
    for (t, c), b, v in p.map(fit, [(t, c) for t in range(2017, 2027) for c in ("g4", "g99")]): E.loc[b, "h" + c] = v
print("A. learned entry, walk-forward 2017-2026")
for i, m in enumerate(ms):
    for c in ("g4", "g99"):
        q = E[(E.mk == i) & (yr >= 2017)]; s = f"  {m:4} {'4R' if c == 'g4' else 'close':5} correlation said-real {np.corrcoef(q['h' + c], q[c])[0, 1]:+.3f}"
        for bar in (.01, .03, .05):
            r = q[q["h" + c] - q.c >= bar].sort_values("e", kind="stable").groupby(["d", "sn"]).head(1); x = r[c] - r.c; s += f"\n       expects {bar:.0%}+: " + " | ".join(f"{n} n {len(z)} win {(z > 0).mean():.0%} {(z * r.u[r.per == j]).mean():+.1f} pts t {tt(z):+.1f}" for n, j in (("2017-19", 0), ("2020-23", 1), ("2023-26", 2)) for z in [x[r.per == j]] if len(z) > 9)
        print(s)
print("\nB. states positive in all three periods on NQ, net points (t) | z against random entries. Chosen after seeing everything, from 705 states")
WW = {m: world(m) for m in ms}; g0 = np.random.default_rng(5)
def rnd(r, m, t, n=60):
    W = WW[m]; u = W["u"]; qt = (W["day"].year * 4 + W["day"].quarter).values; grp = {q: np.flatnonzero(qt == q) for q in np.unique(qt)}; X_ = W["X"]; sn = r.sn.values; e = r.e.values; st = r.st.values; o = []
    for _ in range(n):
        D = np.array([g0.choice(grp[qt[a]]) for a in r.d.values]); s = -sn[:, None]; px = X_["o"][D, e][:, None]; j = np.arange(END)[None]; ok = j >= e[:, None]; h, l = X_["h"][D][:, :END], X_["l"][D][:, :END]; U = u[D][:, None]; fv = np.where(s > 0, h - px, px - l) / U; ad = np.where(s > 0, px - l, h - px) / U; a = first(ok & (ad >= st[:, None])); b = first(ok & (fv >= (t * st)[:, None])) if t < 99 else np.full(len(D), 99999); o.append((np.where((a <= b) & (a < 99999), -st, np.where(b < 99999, t * st, (X_["c"][D, END - 1] - px[:, 0]) * s[:, 0] / U[:, 0])) - CO[m] / U[:, 0]).mean())
    return np.array(o)
def state(m, kind, e0, e1, d0, d1, k0, k1, sd, t, z=True):
    r = E[(E.mk == ms.index(m)) & (E.kind == kind) & (E.e >= e0) & (E.e < e1) & (E.ds >= d0) & (E.ds < d1) & (E.k >= k0) & (E.k < k1) & ((E.sn == sd) | (sd == 0))].sort_values("e", kind="stable").groupby(["d", "sn"]).head(1); x = r[f"g{t}"] - r.c; s = []
    for n, j in (("2012-19", 0), ("2020-23", 1), ("2023-26", 2)):
        v = x[r.per == j]; w = f"{n} n {len(v)} win {(v > 0).mean():.0%} {(v * r.u[r.per == j]).mean():+.1f} (t {tt(v):+.1f}"
        if z: b = rnd(r[r.per == j], m, t); w += f", z {(v.mean() - b.mean()) / b.std():+.1f}"
        s.append(w + ")")
    return " | ".join(s)
for nm, a in (("NY low, 10:30-11:30, low under .4 from the 09:30 open, price .15-.3 off, lows only, 4R", ("NY", 990, 1050, .15, .3, 0, .4, -1, 4)), ("day's extreme 09:30-10:00, over .9 from the 18:00 open, .15-.3 off, both, close", ("day", 930, 960, .15, .3, .9, 9, 0, 99)), ("day's low 19:00-00:00, under .4 from open, .15-.3 off, lows only, close", ("day", 60, 360, .15, .3, 0, .4, -1, 99))):
    print("\n " + nm); [print(f"   {m:4} " + state(m, *a)) for m in ms]; k, e0, e1, d0, d1, k0, k1, sd, t = a
    for lab, v in (("30 min earlier", (k, e0 - 30, e1 - 30, d0, d1, k0, k1, sd, t)), ("30 min later", (k, e0 + 30, e1 + 30, d0, d1, k0, k1, sd, t)), ("price .1-.25", (k, e0, e1, .1, .25, k0, k1, sd, t)), ("price .2-.3", (k, e0, e1, .2, .3, k0, k1, sd, t)), ("other side", (k, e0, e1, d0, d1, k0, k1, 1 if sd else -1, t))): print(f"   NQ {lab:15} " + state("NQ", *v, z=False))
