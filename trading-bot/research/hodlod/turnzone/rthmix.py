"""New York session: price behaviour, implied volatility, volume and the kinds of level in one machine, learned only from earlier years, pooled over NQ, ES, gold. Trades the FIRST touch of the day and side that reaches the bar, in time order.   python rthmix.py -> rthmix.txt"""
from zones import *; from sklearn.ensemble import HistGradientBoostingClassifier as HG; from sklearn.linear_model import LogisticRegression as LR; from sklearn.metrics import roc_auc_score as auc; from concurrent.futures import ThreadPoolExecutor as TP
ms = ("NQ", "ES", "GOLD"); E = pd.concat([pd.read_pickle(f"{TMP}/rth_{m}.pkl").assign(mk=i) for i, m in enumerate(ms)], ignore_index=True); E = E[(E.plc <= 1)].reset_index(drop=True); yr = E.day.dt.year.values; real = (E.plc == 0).values; names = sorted(E.name.unique()); T = range(2017, 2027)
GRP = {"yesterday's extreme": ["yesterday NY far end", "2 days NY far end", "3 days NY far end", "5 days NY far end"], "vwap band": ["VWAP band 2", "VWAP band 2.5", "VWAP band 3"], "yesterday middle": ["yesterday NY middle"], "opening range out": [n for n in names if "+ half" in n or "+ full" in n], "yesterday close": ["yesterday NY close"]}
for k, v in GRP.items(): E["is " + k] = (real & E.name.isin(v)) * 1.
E["lp"] = np.log(E["p0.2"].clip(.01, .99) / (1 - E["p0.2"].clip(.01, .99))); FP = ["lp", "rem", "wild", "min", "k", "k18", "oth", "onl", "gap", "on", "age", "over", "sig", "imp", "relv", "v10", "dow", "side", "y5", "v2", "v5", "v15", "v30", "v60", "mk"]; FA = FP + ["conf"] + ["is " + k for k in GRP]; X = E[FA].replace([np.inf, -np.inf], np.nan).values.astype(np.float32); co = E.mk.map({i: CO[m] for i, m in enumerate(ms)}) / E.u
def fit(a_):
    t, z, kind = a_; y = E[f"y{z}"].values; a, b = yr < t, yr == t
    if kind == "odds": M = LR().fit(X[a][:, [0, 1, 2, 3]], y[a]); return a_, b, M.predict_proba(X[b][:, [0, 1, 2, 3]])[:, 1]
    c = slice(0, len(FP)) if kind == "price" else slice(None); M = HG(max_iter=120, learning_rate=.05, max_leaf_nodes=10, min_samples_leaf=1500, l2_regularization=30).fit(X[a][:, c], y[a]); return a_, b, M.predict_proba(X[b][:, c])[:, 1]
for z in ("0.1", "0.2"):
    for k in ("odds", "price", "all"): E[f"{k}{z}"] = np.nan
with TP(4) as p:
    for (t, z, k), b, v in p.map(fit, [(t, z, k) for t in T for z in ("0.1", "0.2") for k in ("odds", "price", "all")]): E.loc[b, f"{k}{z}"] = v
E["co"] = co; E.to_pickle(f"{TMP}/rthmix.pkl"); P3 = (("2017-19", "2017", "2020-01-01"),) + PER[1:]
for z in ("0.1", "0.2"):
    print(f"\n=== zone {z} sigma. AUC on real levels: time and distance only / + price, volume, implied volatility / + kinds of level")
    for i, m in enumerate(ms):
        for n, a, b in P3: q = E[real & (E.mk == i) & (E.day >= a) & (E.day < b)]; print(f"  {m:4} {n}: " + " / ".join(f"{auc(q['y' + z], q[k + z]):.3f}" for k in ("odds", "price", "all")))
    c = "all" + z
    for th in ((.2, .25, .3) if z == "0.1" else (.35, .4, .45, .5)):
        for i, m in enumerate(ms):
            s = f"  {m:4} {th:.0%}+"
            for n, a, b in P3:
                q = E[real & (E.mk == i) & (E.day >= a) & (E.day < b)]; r = q[q[c] >= th].sort_values("min").groupby(["d", "side"]).head(1)
                if len(r) < 10: s += f" | {n} n {len(r)}"; continue
                s += f" | {n} n {len(r)} said {r[c].mean():.0%} held {r['y' + z].mean():.0%}: " + ", ".join(f"{R}R {((r[f'g{z}_{R}'] - r.co) * r.u).mean():+.1f} (t {tt:+.1f})" for R in (1, 2, 3) for tt in [(r[f'g{z}_{R}'] - r.co).mean() / (r[f'g{z}_{R}'] - r.co).std() * len(r) ** .5])
            print(s)
