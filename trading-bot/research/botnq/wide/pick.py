"""Freeze 20 candidates from the selection days. Rules, fixed before the judgement year is opened:
 own cell: 100+ trades, positive in both halves of the period.
 region: target +-1 step, stop +-1 step (structural stops: the other structural ones), window length +-1 step, and the ranges whose start or end is next to it;
 score = median t of the region; at least 80 % of the region positive; with a filter, each filter alone must be positive too.
 one winner per range x touch x direction, best 20 by score.
    python pick.py -> picks.json"""
import os, json, numpy as np, base as B
M = np.load(os.path.join(B.TMP, "wide_stats.npy"), mmap_mode="r"); nT, nS, nM = len(B.TG), len(B.SLN), len(B.TM); shape = (nT, nS, nM, 2); SI = {s: i for i, s in enumerate(B.SETS)}
def near(a, b): return [r for r in B.RANGES if (r[0] == a and r[1] != b and abs(r[1] - b) <= 210) or (r[1] == b and r[0] != a and abs(r[0] - a) <= 210)]
STOPN = [[k for k in (j - 1, j, j + 1) if 0 <= k <= 5] if j < 6 else [6, 7, 8, 9] for j in range(nS)]; best = []; single = {c: [B.COMBO.index((x, 0)) for x in c if x] for c in B.COMBO}
par = [(single[c] if len(single[c]) == 2 else []) + [0] for c in B.COMBO]
for i, (a, b, u, k, w) in enumerate(B.SETS):
    nb = [i] + [SI[(a, b, v, k, w)] for v in B.UNTIL if abs(B.UNTIL.index(v) - B.UNTIL.index(u)) == 1] + [SI[(x, y, u, k, w)] for x, y in near(a, b)]; A = np.asarray(M[i]); n, m, t, h1, h2 = (A[..., q] for q in range(5)); ok = (n >= 100) & (h1 > 0) & (h2 > 0) & (t > 1.5)
    if not ok.any(): continue
    tt = np.stack([np.asarray(M[x][..., 2]) for x in nb]).reshape(len(nb), len(B.COMBO), *shape); has = np.stack([np.asarray(M[x][..., 0]) for x in nb]).reshape(tt.shape) >= 30; par_ok = np.stack([(m[p[:-1]] > 0).all(0) if len(p) > 1 else np.ones(m.shape[1], bool) for p in par]); cand = np.argwhere(ok & par_ok); top = (-9, None)
    if len(cand) > 1500: cand = cand[np.argsort(-t[tuple(cand.T)])[:1500]]
    for f, x in cand:
        g, j, tm, md = B.EX[x]; T_ = slice(max(g - 1, 0), g + 2); z = tt[:, f][:, T_][:, :, STOPN[j]][..., tm, md]; hh = has[:, f][:, T_][:, :, STOPN[j]][..., tm, md]; z = z[hh]
        if len(z) < 6 or (z > 0).mean() < .8: continue
        sc = float(np.median(z))
        if sc > top[0]: top = (sc, dict(set=i, f=int(f), ex=int(x), n=int(n[f, x]), mean=float(m[f, x]), t=float(t[f, x]), half1=float(h1[f, x]), half2=float(h2[f, x]), region=len(z), region_pos=float((z > 0).mean()), score=sc))
    if top[1]: best.append(top[1])
seen, out = set(), []
for p in sorted(best, key=lambda p: -p["score"]):
    a, b, u, k, w = B.SETS[p["set"]]
    if (a, b, k, w) in seen: continue
    seen.add((a, b, k, w)); p["name"] = B.label(p); out.append(p)
print(len(best), "sets with a stable cell,", len(out), "distinct"); out = out[:20]; json.dump(out, open(os.path.join(B.H, "picks.json"), "w"), indent=1)
for p in out: print(f"{p['score']:.2f} t {p['t']:.2f} n {p['n']} mean {p['mean']:+.2f} halves {p['half1']:+.1f}/{p['half2']:+.1f} region {p['region_pos']:.0%} of {p['region']} | {p['name']}")
