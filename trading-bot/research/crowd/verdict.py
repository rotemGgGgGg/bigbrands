"""Round S8 - one line, two endings (rules in RESULTS.md).  python crowd/verdict.py <nq.pkl>"""
import sys, os, numpy as np
from numba import njit, prange
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F; OUT = []; EN = ("STUCK", "QUICK", "TWICE", "HOLDS")
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def endings(O, H, L, C, A, U, kx):
    """rows: day, minute, side, ending, structure stop in A"""
    T = []
    for d in range(14, len(O)):
        a = A[d]; o = O[d, 930]; b = -1; s = 0
        for q in range(944, 1230, 5):
            z = C[d, q] - o
            if abs(z) > kx * U[d, q]: b = q; s = 1 if z > 0 else -1; break
        if b < 0: continue
        h, l, c = (H[d] - o, L[d] - o, C[d] - o) if s > 0 else (o - L[d], o - H[d], o - C[d]); e0 = h[b - 4:b + 1].max(); ln = lambda q: kx * U[d, q]; gap = lambda x: max(x / a + .01, .03)
        for q in (b + 5, b + 10):
            if c[q] < ln(q): T.append((d, q, -s, 1, gap(h[b - 4:q + 1].max() - c[q]))); break
        e = h[b - 4:b + 21].max(); out = True
        for q in range(b + 5, b + 21, 5): out = out and c[q] > ln(q)
        if c[b + 20] > ln(b + 20) and e - e0 <= .03 * a: T.append((d, b + 20, -s, 0, gap(e - c[b + 20])))
        if out and e - e0 > .03 * a: T.append((d, b + 20, s, 3, gap(c[b + 20] - ln(b + 20))))
        ext = e0; back = -1; trip = False
        for q in range(b + 5, 1260, 5):
            hi = h[q - 4:q + 1].max()
            if hi > ext: ext = hi; back = -1; trip = False
            elif back >= 0 and q - back <= 90 and hi > ln(q): trip = True
            if c[q] < ln(q):
                if trip: T.append((d, q, -s, 2, gap(ext - c[q]))); break
                if back < 0 or q - back > 90: back = q
    return T


@njit(cache=True)
def res(H, L, C, a, d, m, s, st, out):
    """-> R at 1:10, R held to 15:55, after 1 bp"""
    p = C[d, m]; R = st * a; x = (C[d, 1315] - p) * s / R; out[0] = out[1] = x; w = False
    for q in range(m + 1, 1316):
        if ((L[d, q] - p) if s > 0 else (p - H[d, q])) <= -R:
            out[1] = -1.
            if not w: out[0] = -1.
            break
        if not w and ((H[d, q] - p) if s > 0 else (p - L[d, q])) >= 10 * R: w = True; out[0] = 10.
    out[0] -= 1 / R; out[1] -= 1 / R


@njit(parallel=True, cache=True)
def score(H, L, C, A, T, days, N):
    n = len(T); r = np.zeros((n, 2)); K = np.zeros((n, N, 2))
    for j in prange(n):
        d, m, s, st = int(T[j, 0]), int(T[j, 1]), T[j, 2], T[j, 4]; res(H, L, C, A[d], d, m, s, st, r[j]); mv = (C[d, m] - C[d, m - 60]) / A[d]; x = np.zeros(len(days))
        for i in range(len(days)): e = days[i]; x[i] = 1e9 if e == d else abs((C[e, m] - C[e, m - 60]) / A[e] - mv)
        near = np.argsort(x)[:40]; np.random.seed(j)
        for i in range(N): e = days[near[np.random.randint(0, 40)]]; res(H, L, C, A[e], e, m, s, st, K[j, i])
    return r, K


if __name__ == "__main__":
    S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S); O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)]); mv = np.abs(C - O[:, 930:931]); U = np.array([np.full(1380, np.nan) if i < 14 else mv[i - 14:i].mean(0) for i in range(n)])
    da, db = np.flatnonzero((yr <= 2020) & np.isfinite(A)), np.flatnonzero(yr >= 2021); wk = len(db) / 5; R = []
    for k in (1., 1.5):
        T = np.array(endings(O, H, L, C, A, U, k))
        for e in range(4):
            for st in ("structure", "0.10 A"):
                t = T[T[:, 3] == e].copy()
                if st != "structure": t[:, 4] = .1
                y = yr[t[:, 0].astype(int)]; ra, ka = score(H, L, C, A, t[y <= 2020], da, 200); rb, kb = score(H, L, C, A, t[y >= 2021], db, 200)
                for x, nm in enumerate(("1:10", "hold")): R.append((e, k, st, nm, ra[:, x], ka[:, :, x].mean(0), rb[:, x], kb[:, :, x].mean(0), rb[:, 0], np.median(t[:, 4]), 100 * np.mean(ra[:, 0] > 8)))
    for side, g in (("AGAINST - the break failed", (0, 1, 2)), ("WITH - the break holds", (3,))):
        q = sorted([r for r in R if r[0] in g], key=lambda r: -r[4].mean()); say(f"\n===== {side} =====\n  ending, line, stop, exit | 2015-20: trades, mean R (control) | 2021-24: trades a week, mean R (control, 95th), wins, reaches 1:10")
        for r in q: say(f"  {EN[r[0]]:6} x{r[1]:.1f} {r[2]:9} {r[3]} | {len(r[4]):4d} {r[4].mean():+.3f} ({r[5].mean():+.3f}) | {len(r[6]) / wk:.1f} {r[6].mean():+.3f} ({r[7].mean():+.3f}, {np.percentile(r[7], 95):+.3f}) {100 * np.mean(r[6] > 0):3.0f}%  {100 * np.mean(r[8] > 8):4.1f}%")
        q = [r for r in q if len(r[4]) >= 200]; b = q[0]; top = np.percentile(np.max([r[5] for r in q], 0), 95); say(f"  CHOSEN: {EN[b[0]]} x{b[1]} {b[2]} {b[3]} | (a) {b[4].mean():+.3f} vs {top:+.3f} {'PASS' if b[4].mean() > top else 'FAIL'} | (b) {'PASS' if b[6].mean() > np.percentile(b[7], 95) else 'FAIL'} | (c) {'PASS' if b[6].mean() > 0 else 'FAIL'}")
    open(os.path.join(H_, "verdict_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
