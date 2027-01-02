"""Round S4 follow-up (rules in RESULTS.md).  python crowd/grades_check.py <nq.pkl> <spx.pkl>"""
import sys, os, numpy as np
from numba import njit, prange
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import broken as B, grades as G; F = B.F; OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(parallel=True, cache=True)
def both(H, L, C, A, D, M, SD, P):
    """R at 1:10, stop 0.05 A, at the entry's own price: own side, opposite side (the entry minute counts only against the trade)"""
    r = np.zeros((len(D), 2))
    for j in prange(len(D)):
        d, m, p = D[j], M[j], P[j]; s = .05 * A[d]
        for k in (0, 1):
            sd = SD[j] if k == 0 else -SD[j]; x, res = B.trade(H[d], L[d], m, sd, p, s, 10., True); r[j, k] = (10. if res > 0 else -1. if res < 0 else (C[d, 1319] - p) * sd / s)
    return r


if __name__ == "__main__":
    PP = {s["d"]: s for s in F.sessions(sys.argv[2]) if s["d"].year <= 2024}; S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024 and s["d"] in PP]; yr = np.array([s["d"].year for s in S]); n = len(S)
    O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); SH, SL = (1e4 * np.log(np.array([PP[s["d"]][k] for s in S])) for k in "hl"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)])
    X, N = G.collect(O, H, L, C, SH, SL, A); D = np.repeat(np.arange(n), N); X = np.concatenate([X[d, :N[d]] for d in range(n)]).astype(float); m = X[:, 1].astype(int); fam = G.FID[X[:, 0].astype(int)]
    p = C[D, m]                                                  # both sides enter at the close of the signal minute: no help from the resting price
    r = both(H, L, C, A, D, m, X[:, 2], p); cost = 1 / (.05 * A[D]); g = X[:, 6:14].sum(1); hi = g >= 6; rng = np.random.default_rng(0); w = (1 / np.bincount(fam))[fam]; w /= w.mean(); slot = m // 15 * 7 + fam; u, slot = np.unique(slot, return_inverse=True)
    say("1:10 after 1 bp, entry at the close of the signal minute (win% | mean R), and A+ minus the same family in the same 15 minutes")
    for nm, per in (("2015-20", yr[D] <= 2020), ("2021-24", yr[D] >= 2021)):
        h, l = hi & per, ~hi & per; v = r[:, 0] - cost; op = r[:, 1] - cost; av = lambda x, j: (x[j] * w[j]).sum() / w[j].sum(); win = lambda k, j: 100 * av((r[:, k] > 9.9) * 1., j)
        say(f"\n{nm}: {h.sum()} A+ entries on {len(np.unique(D[h]))} days\n  A+               {win(0, h):4.1f}% | {av(v, h):+.3f}\n  A+, other side   {win(1, h):4.1f}% | {av(op, h):+.3f}\n  all the rest     {win(0, l):4.1f}% | {av(v, l):+.3f}")
        q = lambda x: np.bincount(slot[l], (x * w)[l], len(u)) / np.maximum(np.bincount(slot[l], w[l], len(u)), 1e-12); ds = np.unique(D[h]); i = rng.integers(0, len(ds), (2000, len(ds))); bw = np.bincount(D[h], w[h], n)[ds]
        for t, x in (("win, points, same 15 minutes", 100 * ((r[:, 0] > 9.9) - q((r[:, 0] > 9.9) * 1.)[slot])), ("R, same 15 minutes", v - q(v)[slot]), ("win, points, own minus other side", 100. * ((r[:, 0] > 9.9) * 1. - (r[:, 1] > 9.9))), ("R, own minus other side", v - op)):
            bx = np.bincount(D[h], (x * w)[h], n)[ds]; z = bx[i].sum(1) / bw[i].sum(1); say(f"  {t:36} {bx.sum() / bw.sum():+.3f} [{np.percentile(z, 2.5):+.3f}, {np.percentile(z, 97.5):+.3f}]")
        y = [f"{k} {av(v, h & (yr[D] == k)):+.2f}" for k in np.unique(yr[D][h])]; say("  by year, mean R: " + ", ".join(y))
    open(os.path.join(H_, "grades_check_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
