"""Round S13 - on which days does the move run to the end (rules in RESULTS.md).  python crowd/which_days.py <nq.pkl> <spx.pkl>"""
import sys, os, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F; OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def arr(f): S = [s for s in F.sessions(f) if s["d"].year <= 2024]; return [str(s["d"])[:10] for s in S], [1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"]
D, (O, H, L, C) = arr(sys.argv[1]); D2, (O2, _, _, C2) = arr(sys.argv[2]); ix = {d: i for i, d in enumerate(D2)}
rg = H.max(1) - L.min(1); mv, mv2 = np.abs(C - O[:, 930:931]), np.abs(C2 - O2[:, 930:931]); A_ = pd.Series(rg).shift(1).rolling(14).mean().values; VA = A_ / pd.Series(rg).shift(1).rolling(60).mean().values; dh, dl, dc = H[:, 930:1320].max(1), L[:, 930:1320].min(1), C[:, 1319]; X = []; Y = []
for d in range(61, len(D)):
    u = mv[d - 14:d].mean(0); A = A_[d]; o = O[d, 930]
    for q in range(944, 1260, 5):
        z = C[d, q] - o
        if abs(z) > u[q]:
            s = 1 if z > 0 else -1; R = .1 * A; e = C[d, q]; adv = (e - L[d, q + 1:1316]) if s > 0 else (H[d, q + 1:1316] - e); fav = (H[d, q + 1:1316] - e) if s > 0 else (e - L[d, q + 1:1316]); hit = np.flatnonzero(adv >= R); g = -1. if len(hit) else (C[d, 1315] - e) * s / R
            ten = np.flatnonzero(fav >= 10 * R); ten = len(ten) > 0 and (len(hit) == 0 or ten[0] < hit[0]); j = ix.get(D[d], -1); p = d - 1; c5 = np.r_[o, C[d, 934:q + 1:5]]
            X.append([q, abs(o - dc[p]) / A, s * (o - dc[p]) / A, (H[d, :930].max() - L[d, :930].min()) / A, (H[d, 930:q + 1].max() - L[d, 930:q + 1].min()) / A, abs(z) / np.abs(np.diff(c5)).sum(), rg[p] / A, s * (dc[p] - O[p, 930]) / A, s * (2 * (dc[p] - dl[p]) / (dh[p] - dl[p]) - 1), ((e - dh[p]) if s > 0 else (dl[p] - e)) / A, s * (dc[p] - dc[d - 11]) / A, VA[d], s * (C2[j, q] - O2[j, 930]) / mv2[j - 14:j, q].mean() if j >= 14 else np.nan, u[q] / A]); Y.append((int(D[d][:4]), g, g - 1 / R, ten)); break
N = ["TIME", "GAP", "GAP WITH", "NIGHT", "USED", "CLEAN", "YDAY RANGE", "YDAY WITH", "YDAY CLOSE", "OUTSIDE", "TREND", "VOL", "S&P", "BAND"]; X = np.array(X, float); Y = np.array(Y, float); a, b = Y[:, 0] <= 2020, Y[:, 0] >= 2021; g = Y[:, 1]; rng = np.random.default_rng(1)
cut = np.nanpercentile(X[a], [100 / 3, 200 / 3], axis=0); hi, lo = X >= cut[1], X <= cut[0]
def tv(y, k):
    h, l = hi[k].astype(float), lo[k].astype(float); nh, nl = h.sum(0), l.sum(0); mh, ml = y @ h / nh, y @ l / nl; return (mh - ml) / np.sqrt((y ** 2 @ h / nh - mh ** 2) / nh + (y ** 2 @ l / nl - ml ** 2) / nl)
t, tj = tv(g[a], a), tv(g[b], b); top = np.percentile([np.abs(tv(rng.permutation(g[a]), a)).max() for _ in range(2000)], 95); w = lambda k: f"{g[k].mean():+.2f}"
say(f"{a.sum()} trades 2015-20 {w(a)} R, {b.sum()} trades 2021-24 {w(b)} R before cost\n  {'':10} | 2015-20 low / mid / high, t (bar {top:.2f}) | 2021-24 low / mid / high, t")
for i in np.argsort(-np.abs(t)): say(f"  {N[i]:10} | " + " | ".join(f"{w(p & lo[:, i])} / {w(p & ~lo[:, i] & ~hi[:, i])} / {w(p & hi[:, i])}  t {v[i]:+.2f}" for p, v in ((a, t), (b, tj))))
i = int(np.argmax(np.abs(t))); sg = np.sign(t[i]); good = hi[:, i] if sg > 0 else lo[:, i]; pv = np.mean([sg * tv(rng.permutation(g[b]), b)[i] >= sg * tj[i] for _ in range(2000)]); k = b & good; G = (abs(t[i]) > top, pv < .05, g[k].mean() > g[b].mean())
say(f"\nCHOSEN {N[i]}, good = {'high' if sg > 0 else 'low'} third: choice {'PASS' if G[0] else 'FAIL'} | judge p {pv:.3f} {'PASS' if G[1] else 'FAIL'} | better than all {'PASS' if G[2] else 'FAIL'}\n  good days 2021-24: {k.sum() / 208:.1f} a week, after cost {Y[k, 2].mean():+.2f} R (all {Y[b, 2].mean():+.2f}), wins {100 * (g[k] > 0).mean():.0f}%, reaches 1:10 in {100 * Y[k, 3].mean():.1f}%\n  rank correlation of the 14 t values between the periods {pd.Series(t).corr(pd.Series(tj), method='spearman'):+.2f}")
open(os.path.join(H_, "which_days_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
