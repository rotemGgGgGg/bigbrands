"""Round S10 - daily retail flow against NQ, 2026 (rules in RESULTS.md).  python crowd/rtat_s.py <nq.pkl> <folder with TICKER.json>"""
import sys, os, json, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F; OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def load(t, k): return pd.Series({pd.Timestamp(r[0]): r[k] for r in json.load(open(os.path.join(sys.argv[2], t + ".json")))["datatable"]["data"]}, dtype=float).sort_index()
S = [s for s in F.sessions(sys.argv[1]) if str(s["d"])[:10] >= "2025-11-20"]
D = pd.DatetimeIndex([s["d"] for s in S]); O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); mv = np.abs(C - O[:, 930:931]); day = pd.Series(C[:, 1319] - O[:, 930], D); full = pd.Series(C[:, 1319], D).diff(); T = {}
for d in range(14, len(D)):
    u = mv[d - 14:d].mean(0); A = rg[d - 14:d].mean()
    for q in range(944, 1260, 5):
        z = C[d, q] - O[d, 930]
        if abs(z) > u[q]: s = 1 if z > 0 else -1; R = .1 * A; x = (L[d, q + 1:1316].min() - C[d, q]) if s > 0 else (C[d, q] - H[d, q + 1:1316].max()); T[D[d]] = (s, (-1 if x <= -R else (C[d, 1315] - C[d, q]) * s / R) - 1 / R); break
T = pd.DataFrame(T, index=["s", "r"]).T
M = pd.DataFrame({"QQQ": load("QQQ", 3), "LEV": load("TQQQ", 3) - load("SQQQ", 3), "BIG7": pd.concat([load(t, 3) for t in "AAPL MSFT NVDA AMZN META GOOGL TSLA".split()], axis=1).mean(axis=1)})
for k in list(M): M[k + " change"] = M[k].diff()
M["ACTIVITY"] = load("QQQ", 2) + load("TQQQ", 2) + load("SQQQ", 2); same = M.copy(); P = M.shift(1); P = P[P.index.isin(D)].dropna()      # the row of day d holds S of the day before
say(f"{len(P)} days {P.index[0].date()} .. {P.index[-1].date()}, {T.index.isin(P.index).sum()} with a hold trade")
say("\nSAME DAY - what retail did (rank correlation with the NQ move, close to close):"); [say(f"  {k:13} {same[k].reindex(D).corr(full, method='spearman'):+.2f}") for k in M]
a = day.reindex(P.index).values; t = T.reindex(P.index); sd, r = t.s.values, t.r.values
def rc(x, y): k = np.isfinite(x) & np.isfinite(y); return np.corrcoef(pd.Series(x[k]).rank(), pd.Series(y[k]).rank())[0, 1]
def allc(V, w=slice(None)):
    out = []
    for j, k in enumerate(P): x = V[:, j]; c = x - np.median(x); out += [rc(x[w], a[w]), rc((x if k == "ACTIVITY" else c * sd)[w], r[w])]
    return np.array(out)
V = P.values; me = allc(V); n = len(V); h1, h2 = allc(V, slice(0, n // 2)), allc(V, slice(n // 2, n)); Z = np.array([allc(np.roll(V, j, 0)) for j in range(15, n - 15)]); top = np.percentile(np.abs(Z).max(1), 95)
say(f"\nNEXT DAY (S is known before the open). The bar for a hint: {top:.2f}\n  {'':13} | A. the day's move (first half, second half) | B. hold trade, + = pays more when S is WITH it")
for j, k in enumerate(P): say(f"  {k:13} | " + " | ".join(f"{me[i]:+.2f} ({h1[i]:+.2f}, {h2[i]:+.2f}) {'HINT' if abs(me[i]) > top and h1[i] * h2[i] > 0 else 'no'}" for i in (2 * j, 2 * j + 1)))
say(f"  largest: {np.abs(me).max():.2f}, p {np.mean(np.abs(Z).max(1) >= np.abs(me).max()):.2f}")
open(os.path.join(H_, "rtat_s_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
