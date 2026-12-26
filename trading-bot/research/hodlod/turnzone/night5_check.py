"""Second look at the finished night5 finds: win-rate ceilings and the 200 best by early years, real against shuffled."""
import glob, json, numpy as np, pandas as pd
for md in ("real", "shuf"):
    L = pd.DataFrame([json.loads(x) for f in glob.glob(f"night5/{md}_*.jsonl") for x in open(f)])
    T, M, H, Q, P = (np.array(L[c].tolist()) for c in ("t", "month", "hit", "rr", "pts"))
    ok = (M.min(1) >= 15) & (M.max(1) <= 120); T, M, H, Q, P = (a[ok] for a in (T, M, H, Q, P)); st = L.stop.values[ok]
    print(f"\n{md}: {ok.sum()} finds with 15-120 a month")
    e = Q[:, :3].min(1) >= 3.5; j = Q[:, 3] >= 3.5
    print(f"  1:3.5+ in every early block: {e.sum()}, best worst-block wins {H[e][:, :3].min(1).max():.1%}")
    print(f"  1:3.5+ in the judge: {j.sum()}, best judge wins (picked by looking) {H[j][:, 3].max():.1%}")
    for nm, k in (("all", np.ones(len(T), bool)), ("1:3.5+ early", e)):
        i = np.flatnonzero(k); i = i[np.argsort(-T[i][:, :3].min(1))[:200]]
        print(f"  200 best early, {nm}: early worst t {T[i][:, :3].min():.2f}+ | judge wins {H[i, 3].mean():.1%}, 1:{Q[i, 3].mean():.1f}, {P[i, 3].mean():+.1f} pts, median t {np.median(T[i, 3]):+.2f}, stop {st[i].mean():.0f}, {M[i, 3].mean():.0f} a month")
