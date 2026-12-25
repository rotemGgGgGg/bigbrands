"""Table of the New York session levels.   python rthtab.py -> rthtab.txt"""
from zones import *; from sklearn.linear_model import LogisticRegression as LR
ms = ("NQ", "ES", "GOLD"); E = pd.concat([pd.read_pickle(f"{TMP}/rth_{m}.pkl").assign(mk=m) for m in ms], ignore_index=True)
for z in ("0.1", "0.2"):
    lp = lambda q: np.c_[np.log(q["p" + z].clip(.01, .99) / (1 - q["p" + z].clip(.01, .99))), q["min"] / 400, q.wild.clip(0, 3)]; r = E[E.plc > 0]; M = LR().fit(lp(r), r["y" + z]); E["q" + z] = M.predict_proba(lp(E))[:, 1]; E["e" + z] = E["y" + z] - E["q" + z]
def cmp(q, z): A, B = q[q.plc == 0], q[q.plc > 0]; a, b = A["e" + z], B["e" + z]; x = a.mean() - b.mean(); return x, x / np.sqrt(a.var() / max(len(a), 1) + 3 * b.var() / max(len(b), 1)), len(A), A["y" + z].mean(), B["y" + z].mean()
for z in ("0.1", "0.2"):
    R = []
    for n, q in E.groupby("name"): R.append((n, [cmp(q[(q.day >= a) & (q.day < b)], z) for _, a, b in PER], [[cmp(q[(q.mk == m) & (q.day >= a) & (q.day < b)], z)[1] for _, a, b in PER] for m in ms], [q[(q.plc == 0) & (q.day >= a) & (q.day < b)] for _, a, b in PER]))
    R.sort(key=lambda r: -(r[1][0][1] + r[1][1][1])); print(f"\n=== zone {z} sigma, all three markets; sorted by the first two periods. held (random) extra t | t by market NQ ES GOLD, each period 12-19/20-23/23-26"); L1, L2 = [r[1][0][1] + r[1][1][1] for r in R], [r[1][2][1] for r in R]; print(f"rank agreement of the {len(R)} levels, first two periods against the judge: {pd.Series(L1).corr(pd.Series(L2), method='spearman'):+.2f}")
    for r in R[:14] + R[-5:]: print(f"  {r[0]:38}" + " | ".join(f"n {c[2]:4d} {c[3]:.0%} ({c[4]:.0%}) {c[0] * 100:+.1f} t {c[1]:+.1f}" for c in r[1]) + " || " + "  ".join("/".join(f"{t:+.1f}" for t in x) for x in r[2]))
