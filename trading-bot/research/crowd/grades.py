"""Round S4 - is A+ better than C? (rules in RESULTS.md).  python crowd/grades.py <nq.pkl> <spx.pkl>"""
import sys, os, numpy as np
from numba import njit, prange
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import broken as B; E, F = B.E, B.F; OUT = []; MXE = 6000
ING = ["inside higher FVG", "SMT", "liquidity taken", "discount / premium", "kill zone", "yesterday's direction", "displacement", "second entry"]
FID = np.array([list(dict.fromkeys(E.FAM)).index(f) for f in E.FAM])
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def flags(O, H, L, C, d, m, sd, Z, seen, fam, a, out):
    """the eight ingredients for side sd, from candles closed before minute m"""
    z = 0 if sd > 0 else 1; k = m - 1; hi = H[d, :m].max(); lo = L[d, :m].min()
    out[0] = Z[k, z, 1]; out[1] = Z[k, z, 2]; out[2] = Z[k, z, 4]; out[3] = (C[d, k] - (hi + lo) / 2) * sd < 0; out[4] = 930 <= m < 1020 or 1170 <= m < 1260; out[5] = (C[d - 1, 1319] - O[d - 1, 930]) * sd > 0
    for q in range(m - 15, m):
        if (C[d, q] - C[d, q - 5]) * sd > .07 * a: out[6] = 1.
    for f in range(7):
        if f != fam and m - 15 <= seen[z, f] < m: out[7] = 1.


@njit(cache=True)
def day(O, H, L, C, SH, SL, A, X, N, d):
    a = A[d]
    if not np.isfinite(a): return
    ev, n = E.events(O[d], H[d], L[d], C[d], H[d - 1, 930:1320].max(), L[d - 1, 930:1320].min(), a); Z = B.confluence(H[d], L[d], C[d], SH[d], SL[d], a); tot = n.sum(); K = np.zeros((tot, 3)); c = 0
    for k in range(E.NT):
        for i in range(n[k]): K[c, 0] = ev[k, i, 0]; K[c, 1] = k; K[c, 2] = i; c += 1
    o = np.argsort(K[:, 0], kind="mergesort"); seen = np.full((2, 7), -99); j = 0
    while j < tot:
        m = int(K[o[j], 0]); e = j
        while e < tot and K[o[e], 0] == m: e += 1
        if 931 <= m < 1290:
            for q in range(j, e):
                if N[d] >= MXE: break
                k, i = int(K[o[q], 1]), int(K[o[q], 2]); sd = ev[k, i, 1]; p = ev[k, i, 2]; R = max((p - ev[k, i, 3]) * sd, .03 * a); r = X[d, N[d]]; r[0] = k; r[1] = m; r[2] = sd; r[3] = a / R
                x, res = B.trade(H[d], L[d], m, sd, p, R, 2., ev[k, i, 4] > 0); r[4] = 2. if res > 0 else -1. if res < 0 else (C[d, 1319] - p) * sd / R
                x, res = B.trade(H[d], L[d], m, sd, p, .05 * a, 10., ev[k, i, 4] > 0); r[5] = res > 0; r[22] = 1 / R
                flags(O, H, L, C, d, m, sd, Z, seen, FID[k], a, r[6:14]); flags(O, H, L, C, d, m, -sd, Z, seen, FID[k], a, r[14:22]); N[d] += 1
        for q in range(j, e): k, i = int(K[o[q], 1]), int(K[o[q], 2]); seen[0 if ev[k, i, 1] > 0 else 1, FID[k]] = m
        j = e


@njit(parallel=True, cache=True)
def collect(O, H, L, C, SH, SL, A):
    n = len(O); X = np.zeros((n, MXE, 23), np.float32); N = np.zeros(n, np.int64)
    for d in prange(1, n): day(O, H, L, C, SH, SL, A, X, N, d)
    return X, N


if __name__ == "__main__":
    P = {s["d"]: s for s in F.sessions(sys.argv[2]) if s["d"].year <= 2024}; S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024 and s["d"] in P]; yr = np.array([s["d"].year for s in S]); n = len(S)
    O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); SH, SL = (1e4 * np.log(np.array([P[s["d"]][k] for s in S])) for k in "hl"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)])
    X, N = collect(O, H, L, C, SH, SL, A); D = np.repeat(np.arange(n), N); X = np.concatenate([X[d, :N[d]] for d in range(n)]); fam = FID[X[:, 0].astype(int)]; w = (1 / np.bincount(fam, minlength=7))[fam]; w /= w.mean()
    r, t10, own, opp = X[:, 4].astype(float), X[:, 5].astype(float), X[:, 6:14], X[:, 14:22]; a = yr[D] <= 2020; b = ~a; rng = np.random.default_rng(0); say(f"{n} days, {len(X) / 1e6:.2f} million ICT entries 2015-24, at most {N.max()} a day | before cost")
    def boot(hi, lo, v, per, k=1000):
        """A+ minus C, resampling days"""
        ds = np.unique(D[per]); f = lambda j, z: np.bincount(D[j & per], z[j & per], n)[ds]; h1, h0, l1, l0 = f(hi, v * w), f(hi, w), f(lo, v * w), f(lo, w); i = rng.integers(0, len(ds), (k, len(ds))); x = h1[i].sum(1) / h0[i].sum(1) - l1[i].sum(1) / l0[i].sum(1)
        return h1.sum() / h0.sum() - l1.sum() / l0.sum(), np.percentile(x, 2.5), np.percentile(x, 97.5)
    av = lambda v, j: (v[j] * w[j]).sum() / w[j].sum()
    for nm, g in (("SIMPLE GRADE - how many ingredients are there", own.sum(1)), ("CLEAR - mine minus the other side", own.sum(1) - opp.sum(1))):
        say(f"\n{nm}\n  grade | 2015-20: entries, win 1:2, R, 1:10 win | 2021-24: the same")
        for s in np.unique(g):
            j = g == s
            if (j & b).sum() > 2000: say(f"  {s:+4.0f}  | " + " | ".join(f"{(j & p).sum():7d} {100 * av((r > 1.9) * 1., j & p):5.1f}% {av(r, j & p):+.3f} {100 * av(t10, j & p):4.1f}%" for p in (a, b)))
        lo, hi = np.quantile(g[a], .5), np.quantile(g[a], .95); h, l = g >= hi, g <= lo; ans = []
        for v, t in ((r, "R at 1:2"), (t10 * 100, "1:10 win, % points")):
            u = [boot(h, l, v, p) for p in (a, b)]; real = all(x[1] > 0 for x in u) or all(x[2] < 0 for x in u); say(f"  A+ (>= {hi:.0f}) minus C (<= {lo:.0f}), {t}: " + " | ".join(f"{x[0]:+.3f} [{x[1]:+.3f}, {x[2]:+.3f}]" for x in u) + f" -> {('BETTER' if u[0][0] > 0 else 'WORSE') if real else 'NO REAL DIFFERENCE'}")
    say("\nEach ingredient alone: R with it minus R without it, 2015-20 | 2021-24")
    for i, nm in enumerate(ING): j = own[:, i] > 0; say(f"  {nm:22} " + " | ".join("%+.3f [%+.3f, %+.3f]" % boot(j, ~j, r, p, 400) for p in (a, b)))
    M = []
    for q in range(1000):
        k = rng.choice(8, rng.integers(3, 7), replace=False); c = np.zeros(8, np.float32); c[k] = rng.exponential(1, len(k)); g = own @ c - (opp @ c if q % 2 else 0) + rng.random(len(own), np.float32) * 1e-4; lo, hi = np.quantile(g[a][::7], (.5, .95)); h, l = g >= hi, g <= lo
        M.append([av(v, h & p) - av(v, l & p) for v in (r, t10 * 100) for p in (a, b)] + [av(r, h & b), 100 * av(t10, h & b), av(r - X[:, 22], h & b)])
    M = np.array(M); say("\n1,000 MENTORS, each with his own A+"); say(f"  A+ better than C: {100 * np.mean(M[:, 0] > 0):.0f}% of them in 2015-20, {100 * np.mean(M[:, 1] > 0):.0f}% in 2021-24, {100 * np.mean((M[:, 0] > 0) & (M[:, 1] > 0)):.0f}% in both | average gap {M[:, 0].mean():+.3f} R, {M[:, 1].mean():+.3f} R | the two periods agree: correlation {np.corrcoef(M[:, 0], M[:, 1])[0, 1]:+.2f}")
    say(f"  1:10: A+ better for {100 * np.mean(M[:, 2] > 0):.0f}% and {100 * np.mean(M[:, 3] > 0):.0f}% | best A+ of any mentor in 2021-24: {M[:, 5].max():.1f}% at 1:10")
    k = np.argsort(-M[:, 0])[:10]; say(f"  the ten best mentors of 2015-20: gap {M[k, 0].mean():+.3f} R then -> {M[k, 1].mean():+.3f} R in 2021-24; their A+ made {M[k, 4].mean():+.3f} R before cost, {M[k, 6].mean():+.3f} after 1 bp"); say(f"  all entries in 2021-24: {av(r, b):+.3f} R before cost, {av(r - X[:, 22], b):+.3f} after, 1:10 win {100 * av(t10, b):.1f}%")
    open(os.path.join(H_, "grades_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
