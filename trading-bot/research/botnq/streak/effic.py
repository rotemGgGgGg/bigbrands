"""Points earned per point risked (full stop of all contracts) for version B's entry: exits grid, neighbours, periods. Then the real 38 months on accounts, and random years.   python effic.py grid | accounts | ticks"""
import sys, time, numpy as np, pandas as pd, more as M; from multiprocessing import Pool
AD = [(0, 0), (1, 10), (1, 20), (1, 30), (1, 40), (2, 10), (2, 20), (2, 30)]; G = [(t, s, n, x) for t in (8, 10, 12, 15) for s in (100, 150, 200, 250, 300) for n, x in AD]
full = lambda c: (c[2] + 1) * (c[1] + 1.7) - c[3] * c[2] * (c[2] + 1) / 2
def g1(c): a, b = M.st("raw", M.window("raw", M.B, cfg=c)), M.st("price", M.window("price", M.B, cfg=c)); return c, a, b
def grid():
    with Pool(12) as p: Q = p.map(g1, G, 2)
    e = np.array([[100 * a[k][2] / full(c) for k in "ab"] + [100 * b["mean"] / full(c)] for c, a, b in Q]); o = np.argsort(-e[:, 0]); print("rank correlation of return on risk, to Dec 2025 against the last year:", round(float(pd.Series(e[:, 0]).corr(pd.Series(e[:, 1]), method="spearman")), 2)); rk = pd.Series(-e[:, 1]).rank().astype(int).values
    row = lambda i: (lambda c, a, b: print(f"  target {c[0]:2d} stop {c[1]} adds {c[2]}x{c[3]:2d}: {a['n']} trades, losers {a['los']:2d}, longest {a['long']:3d}, mean {a['mean']:+5.2f}, risk {full(c):4.0f} points | return on risk: to Dec25 {e[i,0]:.2f}%, last year {e[i,1]:+.2f}% (rank {rk[i]}/{len(G)}), old {e[i,2]:+.2f}%"))(*Q[i])
    print("best 10 by the first period"); [row(i) for i in o[:10]]; print("target 10, all"); [row(i) for i, c in enumerate(G) if c[0] == 10 and c[1] in (150, 200, 300)]
    for n, x in AD: k = [i for i, c in enumerate(G) if c[2:] == (n, x)]; print(f"  adds {n}x{x}: average over 20 target/stop pairs, to Dec25 {e[k,0].mean():.2f}%, last year {e[k,1].mean():+.2f}%, old {e[k,2].mean():+.2f}%")
def acc(a):
    import speed as S, factory as FA
    name, pe, pf, nmax = a; cfg = S.SETS[name][1]; W = S.weeks("raw", name)[0]; D = [(7 * j + q, t) for j, w in enumerate(W) for q, t in w]; b, d, ps, pay = S.life(S.R["150K"], D, S.full(cfg), pe, pf, nmax=99, legs=cfg[2] + 1)
    r = {w: S.summ([S.life(S.R["150K"], P, S.full(cfg), pe, pf, nmax=nmax, legs=cfg[2] + 1) for P in S.paths(name, w, 1000, 11)], 200) for w in ("same", "x2", "old")}; return a, (b, d, ps, len(pay), sum(x for _, x in pay) - 200 * b, pay[0][0] if pay else None), r
def accounts():
    import speed as S
    L = [(n, ("fix", e), ("fix", f), 2) for n in ("B stop 300, 2 adds", "B stop 200, 2 adds", "B stop 200, 1 add") for e, f in ((3, 3), (4, 4), (5, 5), (6, 4), (6, 6), (8, 4), (8, 6), (10, 6), (20, 6))]
    with Pool(12) as p: Q = p.map(acc, L, 1)
    for (n, e, f, _), (b, d, ps, k, net, fp), r in Q: print(f"{n:19s} {e[1]:2d} then {f[1]}: REAL 37 months {b} accounts, {d} burned, first payout month {fp/30.4 if fp else 0:4.1f}, {k} payouts, net ${net:,.0f} | 2 accounts, 1000 random years: " + " | ".join(f"{w} 3mo {v['p90']:.0%} 6mo {v['p180']:.0%} year {v['py']:.0%} burned {v['dead']:.0%} median {v['medy']:,.0f} mean {v['y']:,.0f} good {v['hi']:,.0f}" for w, v in r.items()))
def tk(c):
    import final as F; X = F.run((*c, "not Wednesday", "day direction with")); d = .28 * (X.adds + 1); p = X.pts - d; z = X.src == "ticks"; q = p.values; r = np.diff(np.flatnonzero(np.r_[True, q > 0, True] == 0) if False else np.flatnonzero(np.r_[True, q <= 0, True])) - 1; return c, len(q), int((q <= 0).sum()), q.mean(), int(r.max()), r.mean(), int(z.sum()), int((q[z] <= 0).sum()), q[z].mean(), q.min()
def ticks():
    import tick_engine as T
    with Pool(7, T.swap) as p:
        for c, n, l, m, lg, av, tn, tl, tm, w in p.imap(tk, [(10, 400, 2, 20), (10, 200, 2, 20), (10, 200, 1, 20), (10, 250, 1, 20), (10, 250, 1, 15), (10, 250, 1, 25)], 1): print(f"  target {c[0]} stop {c[1]} adds {c[2]}x{c[3]}: {n} trades, {l} losers, win {1-l/n:.1%}, longest {lg}, average run {av:.0f}, mean {m:+.2f}, worst {w:.0f} | ticks of the last year: {tl}/{tn}, {tm:+.2f}", flush=True)
if __name__ == "__main__": t0 = time.time(); {"grid": grid, "accounts": accounts, "ticks": ticks}[sys.argv[1]](); print(f"{time.time()-t0:.0f}s")
