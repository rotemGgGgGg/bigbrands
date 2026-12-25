"""Why does the end of the range (10:05) matter so much, and is there a version that does not care? Range from 08:45, entries until 12:00, target 10, stop 250, one add. Points per 1 MNQ first entry, minute bars, after fees.
1) every end from 09:45 to 10:25, minute by minute; 2) which days make the difference; 3) filters judged by the AVERAGE over the 31 ends 09:50-10:20, not by the best one.   python robust.py -> robust.txt"""
import itertools, numpy as np, pandas as pd, more as M, oldyears as Y; from multiprocessing import Pool
O, C = Y.O, (10, 250, 1, 20); h = lambda x: f"{x//60:02d}:{x%60:02d}"
def sig(b, age=0, wait=0, until=720):                                                      # age: the extreme is at least this many minutes older than the range end; wait: the level must also hold untouched this long after the end
    z = M.Z(); g = M.ok("raw", Y.signals(z, 525, b, until - b)); di = g[:, 0].astype(int); R = slice(525 + O, b + O); H, L = np.nan_to_num(z["M"]["h"][di][:, R], nan=-1e9), np.nan_to_num(z["M"]["l"][di][:, R], nan=1e9); n = b - 525
    last = np.where(g[:, 1] > 0, n - 1 - H.argmax(1), n - 1 - L.argmin(1)); return g[(last >= age) & (g[:, 2] >= b + wait)]
def tr(b, cfg=C, **k): return M.join(M.run("raw", sig(b, **k), cfg=cfg))
def stat(T): p = T[:, 4]; d = M.Z()["days"][T[:, 0].astype(int)] >= M.MID; f = lambda q: (len(q), int((q <= 0).sum()), q.mean() if len(q) else 0., q.sum()); return f(p[~d]), f(p[d])
def ends(b): T = tr(b); return b, stat(T), {str(M.Z()["days"][int(x[0])].date()): x[4] for x in T if x[4] < -50}
def var(a): cfg, k = a; return a, [stat(tr(b, cfg, **k)) for b in range(590, 621)]
if __name__ == "__main__":
    V = [(C, dict(age=a, wait=w, until=u)) for a in (0, 5, 10, 20, 30, 45) for w in (0, 5, 10, 20, 30) for u in (720, 780)] + [((t, s, n, x), dict(age=a, wait=w)) for t, s, n, x in ((10, 100, 0, 0), (10, 150, 1, 20), (10, 200, 1, 20), (10, 300, 1, 20), (15, 250, 1, 20), (20, 100, 0, 0), (20, 250, 1, 20), (30, 150, 0, 0)) for a, w in ((0, 0), (10, 0), (20, 0), (0, 10), (20, 10))]
    with Pool(12) as p: E = p.map(ends, range(585, 626), 1); R = p.map(var, V, 1)
    print("1) range end: trades, losers, points a trade | last year"); [print(f"  {h(b)}  {a[0]:3d} {a[1]:2d} {a[2]:+6.2f} | {l[0]:3d} {l[1]:2d} {l[2]:+6.2f}") for b, (a, l), _ in E]
    B = pd.DataFrame({h(b): pd.Series(x, dtype=float) for b, _, x in E}).sort_index(); print("\n2) big losers (over 50 points): on how many of the 41 ends each day loses, and at 10:05"); print("\n".join(f"  {d}: {int(r.notna().sum())} ends, from {r.first_valid_index()} to {r.last_valid_index()}, 10:05 {'LOSES' if pd.notna(r['10:05']) else 'ok'}" for d, r in B.iterrows()))
    print("\n3) average over 31 ends: points a trade / worst end / win rate / ends in profit | last year the same"); o = []
    for (c, k), S in R:
        f = lambda i: (np.mean([s[i][0] for s in S]), np.mean([s[i][2] for s in S]), min(s[i][2] for s in S), 1 - sum(s[i][1] for s in S) / sum(s[i][0] for s in S), np.mean([s[i][3] > 0 for s in S])); o.append((c, k, f(0), f(1)))
    g = lambda x: f"n {x[0]:4.0f} avg {x[1]:+6.2f} worst {x[2]:+7.2f} win {x[3]:.1%} ends+ {x[4]:4.0%}"
    print("  base", g(o[0][2]), "|", g(o[0][3])); [print(f"  {c} {k}  {g(a)} | {g(l)}") for c, k, a, l in sorted(o, key=lambda z: -z[2][1])[:14]]; print("  rank correlation before / last year over", len(o), "variants:", round(pd.Series([x[2][1] for x in o]).corr(pd.Series([x[3][1] for x in o]), method="spearman"), 2))
