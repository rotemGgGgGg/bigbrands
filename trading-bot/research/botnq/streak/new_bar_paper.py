"""How his "762 trades, 0 losers" can appear on paper: the search of new_bar.py, but filled exactly AT the level and fitted on the whole 38 months at once. The same versions are then re-run with realistic fills.
Also with shuffled measures: does a meaningless filter get there too?   python new_bar_paper.py"""
import time, numpy as np, new_bar as N; from multiprocessing import Pool; Y = N.Y; MO = 37.2
def ideal(cfg): Z, f, g, d, X = N.prep("raw"); return Y.sim(Z, g, f, *cfg, slip=0.)[0] - .28 * (cfg[2] + 1)
def job(a):
    cfg, seed = a; Z, f, g, d, X = N.prep("raw"); al = np.ones(len(g), bool)
    if seed: X = X.iloc[np.random.default_rng(seed).permutation(len(X))].reset_index(drop=True)
    if ("q", seed) not in N.S: c = N.cuts(X, al); m = np.array([N.mask(X, q) for q in c]).astype(np.float32); n = m @ m.T; i, j = np.where(np.triu((n >= 650) & (n <= 900))); N.S["q", seed] = c, m, i, j, n
    c, m, i, j, n = N.S["q", seed]; w = lambda v: ((m * v.astype(np.float32)) @ m.T)[i, j]; p = ideal(cfg); r = N.pts(cfg, "raw")[0]; k = 2 * N.size(cfg); L, s = w(p < 0), w(p) * k; L2, s2 = w(r < 0), w(r) * k; o = []
    for q in np.lexsort((-s, L))[:3]: o.append((int(round(L[q])), -float(s[q]), cfg, c[i[q]], c[j[q]], int(n[i[q], j[q]]), int(round(L2[q])), float(s2[q])))
    return seed, o
if __name__ == "__main__":
    t0 = time.time(); N.prep("raw")
    with Pool(6) as p: Q = p.map(job, [(c, s) for s in range(6) for c in N.CF], 12)
    print("his claim: 762 trades, 0 losers, $143,000")
    for s in range(6):
        R = sorted((r for z, o in Q if z == s for r in o if -r[1] > 20000), key=lambda r: r[:2]); print("\nreal measures" if s == 0 else f"shuffled measures {s}")
        for r in R[:6 if s == 0 else 1]: print(f"  t{r[2][0]} s{r[2][1]} adds {r[2][2]}x{r[2][3]} | {r[3][:2]} {r[4][:2]} | {r[5]} trades | filled at the level: losers {r[0]}, ${-r[1]:,.0f} | realistic: losers {r[6]}, ${r[7]:,.0f}")
    print(f"{time.time()-t0:.0f}s")
