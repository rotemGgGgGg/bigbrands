"""More trades from OLD levels: the first touch of a fixed range's high / low, level at least A minutes old at the range end. Every version is judged by its average over 16 range ends (09:50-10:20, every 2 minutes), never by one end. Target 10, stop 250, one add; bars, after fees; before | last year.   python moreold.py -> moreold.txt"""
import numpy as np, pandas as pd, more as M, oldlevel as L, oldyears as Y, agecheck as A; from multiprocessing import Pool
O = Y.O; ENDS = range(590, 621, 2)
def tr(a, b, lo, until, wed, dirn, c=(10, 250, 1, 20)):
    z = L.data("NQ"); g = Y.signals(z, a, b, until - b); di = g[:, 0].astype(int); k = (z["days"][di] >= Y.CUT) & np.isfinite(z["op"][di]) & ~z["short"][di]
    if not wed: k &= z["dow"][di] != 2
    if dirn: k &= (g[:, 3] - z["op"][di]) * g[:, 1] > 0
    g = g[k]; g = g[A.age(z, g, b, a) >= lo]; p, ex, ad, w = Y.sim(z, g, np.ones(len(z["days"])), *c, comm=M.FEE); return M.join(np.c_[g, p, ex, ad, w])
def job(a): return a, [L.st("NQ", tr(a[0], b, *a[1:])) for b in ENDS]
h = lambda x: f"{x%1440//60:02d}:{x%60:02d}"
if __name__ == "__main__":
    G = [(s, lo, u, w, d, c) for s in (-360, 0, 420, 480, 510, 525, 540) for lo in (10, 20, 30) for u in (720, 780, 840, 900) for w in (False, True) for d in (True, False) for c in ((10, 250, 1, 20), (15, 250, 1, 20))]
    with Pool(12) as p: Q = p.map(job, G, 4)
    R = []
    for a, S in Q: f = lambda i: (np.mean([s[i][0] for s in S]), np.mean([s[i][1] for s in S]), sum(s[i][0] * s[i][2] for s in S) / sum(s[i][0] for s in S), min(s[i][2] for s in S)); R.append((a, f(0), f(1)))
    g = lambda x: f"n {x[0]:4.0f} losers {x[1]:4.1f} ({1-x[1]/x[0]:.1%}) avg {x[2]:+6.2f} worst end {x[3]:+6.2f}"; nm = lambda a: f"since {h(a[0])}, age {a[1]}+, until {h(a[2])}{', Wed too' if a[3] else ''}{'' if a[4] else ', both sides'}, target {a[5][0]}"
    q = pd.DataFrame([(r[1][2], r[2][2]) for r in R]); print(len(G), "versions, rank correlation of the average before / last year", round(q[0].corr(q[1], method="spearman"), 2)); print("base", *[f"{nm(a)}: {g(x)} | {g(y)}" for a, x, y in R if a == (525, 10, 720, False, True, (10, 250, 1, 20))])
    print("most points before, win 97.5 %+, every end in profit"); [print(f"  {nm(a)}: {g(x)} | {g(y)}") for a, x, y in sorted([r for r in R if r[1][3] > 0 and r[1][1] / r[1][0] <= .025], key=lambda r: -r[1][0] * r[1][2])[:12]]
    print("marginals"); 
    for i, n in enumerate(("start", "age", "until", "Wednesday", "with the day", "target")):
        for v in sorted({r[0][i] for r in R}, key=str): X = [r for r in R if r[0][i] == v]; print(f"  {n} {h(v) if i in (0, 2) else v}: " + " | ".join(f"n {np.mean([r[j][0] for r in X]):4.0f} avg {np.mean([r[j][2] for r in X]):+6.2f} losers {np.mean([r[j][1] / r[j][0] for r in X]):.1%}" for j in (1, 2)))
