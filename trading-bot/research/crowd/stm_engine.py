"""Round S1 - the S engine (rules in RESULTS.md).  python crowd/stm_engine.py <nq.pkl>"""
import sys, os, numpy as np
from numba import njit, prange
from concurrent.futures import ThreadPoolExecutor
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F
OUT = []; NT = 47; MX = 900; NF = 9
FAM = ["FVG"] * 6 + ["inverse FVG"] * 3 + ["order block"] * 3 + ["MSS"] * 3 + ["OTE"] * 9 + ["liquidity sweep"] * 15 + ["ORB"] * 8
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def row(E, k, i, m, sd, p, st, lim): E[k, i, 0] = m; E[k, i, 1] = sd; E[k, i, 2] = p; E[k, i, 3] = st; E[k, i, 4] = lim


@njit(cache=True)
def put(E, N, k, m, sd, p, st, lim):
    if 480 <= m < 1290 and N[k] < MX and (p - st) * sd > 0: row(E, k, N[k], m, sd, p, st, lim); N[k] += 1


@njit(cache=True)
def wait(E, N, k, H, L, m0, m1, sd, p, st):
    """resting order at p from minute m0 to m1"""
    for m in range(m0, min(m1, 1290)):
        if (L[m] <= p) if sd > 0 else (H[m] >= p): put(E, N, k, m, sd, p, st, 1.); return


@njit(cache=True)
def events(O, H, L, C, PH, PL, a):
    """every ICT entry of one day, known only from closed candles -> E[trigger, i] = minute, side, entry, stop, resting; sorted by minute"""
    E = np.zeros((NT, MX, 5)); N = np.zeros(NT, np.int64); TF = (1, 5, 15); fr = (.62, .705, .79)
    for ti in range(3):
        t = TF[ti]; nb = 1380 // t; bo = np.zeros(nb); bh = np.zeros(nb); bl = np.zeros(nb); bc = np.zeros(nb)
        for b in range(nb): bo[b] = O[b * t]; bc[b] = C[b * t + t - 1]; bh[b] = H[b * t:b * t + t].max(); bl[b] = L[b * t:b * t + t].min()
        for sg in (1, -1):                                       # mirror the market for the short side
            hi = bh if sg > 0 else -bl; lo = bl if sg > 0 else -bh; op = bo * sg; cl = bc * sg; sh = np.nan; sl = np.nan; state = 0
            for b in range(12, nb):
                e = (b + 1) * t - 1
                if e >= 1290: break
                if hi[b - 2] > max(hi[b - 3], hi[b - 4]) and hi[b - 2] > max(hi[b - 1], hi[b]): sh = hi[b - 2]; state = 1
                if lo[b - 2] < min(lo[b - 3], lo[b - 4]) and lo[b - 2] < min(lo[b - 1], lo[b]): sl = lo[b - 2]
                if e < 470: continue
                g0, g1 = hi[b - 2], lo[b]
                if g1 - g0 > .01 * a:
                    wait(E, N, ti * 2, H, L, e + 1, e + 1 + 12 * t, sg, g1 * sg, lo[b - 2] * sg); wait(E, N, ti * 2 + 1, H, L, e + 1, e + 1 + 12 * t, sg, (g0 + g1) / 2 * sg, lo[b - 2] * sg)
                    for q in range(b + 1, min(b + 20, nb)):
                        if cl[q] < g0: put(E, N, 6 + ti, (q + 1) * t - 1, -sg, cl[q] * sg, max(g1, hi[q]) * sg, 0.); break
                body = np.abs(cl[b - 10:b] - op[b - 10:b]).mean()
                if cl[b] - op[b] > 1.5 * body and cl[b] > hi[b - 1] and cl[b - 1] < op[b - 1]: wait(E, N, 9 + ti, H, L, e + 1, e + 1 + 20 * t, sg, op[b - 1] * sg, lo[b - 1] * sg)
                if state == 1 and cl[b] > sh and np.isfinite(sl):
                    state = 0; bot = lo[b - 10:b + 1].min(); put(E, N, 12 + ti, e, sg, cl[b] * sg, bot * sg, 0.)
                    for f in range(3): wait(E, N, 15 + ti * 3 + f, H, L, e + 1, e + 1 + 20 * t, sg, (hi[b] - fr[f] * (hi[b] - bot)) * sg, bot * sg)
                for v in range(5):                               # sweep of a low, close back above
                    if v == 0: z = PL if sg > 0 else -PH; ok = True
                    elif v == 4: hr = e // 60; z = (L[hr * 60 - 60:hr * 60].min() if sg > 0 else -H[hr * 60 - 60:hr * 60].max()); ok = True
                    else:
                        u0, u1 = ((0, 930), (0, 360), (480, 660))[v - 1]; ok = b * t >= u1; z = (L[u0:u1].min() if sg > 0 else -H[u0:u1].max()) if ok else 0.
                    if ok and lo[b] < z and cl[b] > z and cl[b - 1] > z: put(E, N, 24 + v * 3 + ti, e, sg, cl[b] * sg, lo[b] * sg, 0.)
    for j in range(4):
        n = (5, 15, 30, 60)[j]; h = H[930:930 + n].max(); l = L[930:930 + n].min()
        for sg in (1, -1):
            edge, far = (h, l) if sg > 0 else (l, h)
            for m in range(930 + n + 4, 1290, 5):
                if (C[m] - edge) * sg > 0: put(E, N, 39 + j * 2, m, sg, C[m], far, 0.); wait(E, N, 40 + j * 2, H, L, m + 1, m + 60, sg, edge, (h + l) / 2); break
    for k in range(NT): o = np.argsort(E[k, :N[k], 0], kind="mergesort"); E[k, :N[k]] = E[k, :N[k]][o]
    return E, N


@njit(cache=True)
def day(O, H, L, C, A, rand, X, Q, d):
    W = ((480, 1290), (930, 1290), (930, 1020), (960, 1020), (1170, 1290)); SM = (.6, 1., 1.5)
    a = A[d]
    if not np.isfinite(a): return
    E, N = events(O[d], H[d], L[d], C[d], H[d - 1, 930:1320].max(), L[d - 1, 930:1320].min(), a); mid = O[d, 360]; pc = C[d - 1, 1319]; np.random.seed(d)
    for k in range(NT):
        if rand:                                             # same side and risk, 10-90 minutes later, at the market
            for i in range(N[k]):
                m = min(int(E[k, i, 0]) + np.random.randint(10, 91), 1289); r = E[k, i, 2] - E[k, i, 3]; row(E, k, i, m, E[k, i, 1], C[d, m], C[d, m] - r, 0.)
            o = np.argsort(E[k, :N[k], 0], kind="mergesort"); E[k, :N[k]] = E[k, :N[k]][o]
        for w in range(5):
            for s in range(3):
                for g in (1., 2., 3.):
                    for bias in range(3):
                        free = 0; cnt = 0
                        for i in range(N[k]):
                            m = int(E[k, i, 0]); sd = E[k, i, 1]; p = E[k, i, 2]
                            if m < W[w][0] or m < free: continue
                            if m >= W[w][1] or cnt == 3: break
                            if (bias == 1 and (mid - p) * sd <= 0) or (bias == 2 and (p - pc) * sd <= 0): continue
                            R = max((p - E[k, i, 3]) * sd * SM[s], .03 * a); st = p - sd * R; tg = p + sd * g * R; z = 0 if sd > 0 else 1; cnt += 1; X[d, m, z, 1] += 1; res = 0.; q = m
                            if E[k, i, 4] > 0 and ((L[d, m] <= st) if sd > 0 else (H[d, m] >= st)): res = -1.
                            while res == 0. and q < 1319:
                                X[d, q, z, 0] += 1; u = (C[d, q] - p) * sd; X[d, q, z, 2] += u < 0; X[d, q, z, 3] += q - m; v = (C[d, q] - st) * sd; X[d, q, z, 4] += v < .1 * a; X[d, q, z, 5] += v < .3 * a; q += 1
                                if (L[d, q] <= st) if sd > 0 else (H[d, q] >= st): res = -1.
                                elif (H[d, q] >= tg) if sd > 0 else (L[d, q] <= tg): res = g
                            if res == -1.: X[d, q, z, 6] += 1; X[d, q, z, 7] += R / a
                            elif res > 0: X[d, q, z, 8] += 1
                            else: res = (C[d, 1319] - p) * sd / R
                            free = q + 1; Q[d, k, 0] += 1; Q[d, k, 1] += res > 0; Q[d, k, 2] += res - 1. / R


@njit(parallel=True, cache=True)
def engine(O, H, L, C, A, rand):
    """-> X[day, minute, side, feature] and the traders' own results per trigger: trades, wins, sum R"""
    n = len(O); X = np.zeros((n, 1380, 2, NF), np.float32); Q = np.zeros((n, NT, 3))
    for d in prange(1, n): day(O, H, L, C, A, rand, X, Q, d)
    return X, Q


@njit(cache=True)
def moments(O, H, L, C, A):
    """-> rows: day, minute, side z (0 = new low), final?, 1:10 result, then the T+P features"""
    R = []
    for d in range(len(O)):
        a = A[d]
        if not np.isfinite(a): continue
        for z in (0, 1):
            h, l, c = (H[d], L[d], C[d]) if z == 0 else (-L[d], -H[d], -C[d]); o = O[d] if z == 0 else -O[d]; ext = l[930:945].min(); last = 930; bk = -1
            for m in range(945, 1260):
                if l[m] < ext:
                    gap = m - last; ext = l[m]; last = m
                    if m // 5 == bk: continue
                    bk = m // 5; fin = l[m + 1:1320].min() >= ext - .05 * a; s = .05 * a; p = o[m + 1]; r = (c[1315] - p) / s
                    for q in range(m + 1, 1316):
                        if l[q] <= p - s: r = -1.; break
                        if h[q] >= p + 10 * s: r = 10.; break
                    top = h[930:m + 1].max()
                    R.append((float(d), float(m), float(z), 1. if fin else 0., r - 1. / s, float(m), (o[930] - ext) / a, (top - ext) / a, (c[m] - ext) / a, (c[m - 5] - c[m]) / a, (c[m - 15] - c[m]) / a, (c[m - 60] - c[m]) / a,
                              float(gap), (h[:m + 1].max() - l[:m + 1].min()) / a, (l[:930].min() - ext) / a, (o[360] - c[m]) / a, (h[m - 15:m + 1].max() - l[m - 15:m + 1].min()) / a))
    return np.array(R)


def crowd_features(X, M):
    d, m, z = (M[:, i].astype(int) for i in range(3)); cs = np.cumsum(X, 1, dtype=np.float64); f = []
    for side in (z, 1 - z):                                      # first the trapped side (longs at a new low), then the winners
        g = X[d, m, side].astype(float); op = g[:, 0]; f += [op, g[:, 2], g[:, 2] / (op + 1), g[:, 3] / (op + 1), g[:, 4], g[:, 5], g[:, 4] / (op + 1)]
        for w in (5, 15, 60): x = cs[d, m, side] - cs[d, m - w, side]; f += [x[:, 1], x[:, 6], x[:, 7], x[:, 8]]
        x = cs[d, m, side] - cs[d, 929, side]; f += [x[:, 1], x[:, 6], x[:, 6] / (x[:, 1] + 1)]
    return np.array(f).T


if __name__ == "__main__":
    from sklearn.ensemble import HistGradientBoostingClassifier as G; from sklearn.metrics import roc_auc_score as auc
    S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S)
    O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)])
    M = moments(O, H, L, C, A); y = M[:, 3]; Y = yr[M[:, 0].astype(int)]; tr, va, te = Y <= 2019, Y == 2020, Y >= 2021; TP = np.c_[M[:, 5:], M[:, 2]]
    X, Q = engine(O, H, L, C, A, False); sS = crowd_features(X, M); q = Q.sum(0); say(f"{n} days, {q[:, 0].sum() / 1e6:.1f} million S trades, {NT * 135} traders, {len(M)} moments ({te.sum()} judged), base rate of a real turn {100 * y[te].mean():.1f}%")
    say("\nhow stupid is S? (win% | mean R after 1 bp)")
    for f in dict.fromkeys(FAM): k = np.array(FAM) == f; say(f"  {f:16} {100 * q[k, 1].sum() / q[k, 0].sum():4.1f}% | {q[k, 2].sum() / q[k, 0].sum():+.3f}")
    say(f"  {'all S':16} {100 * q[:, 1].sum() / q[:, 0].sum():4.1f}% | {q[:, 2].sum() / q[:, 0].sum():+.3f}"); del X
    X, Q2 = engine(O, H, L, C, A, True); sR = crowd_features(X, M); q = Q2.sum(0); say(f"  {'random minutes':16} {100 * q[:, 1].sum() / q[:, 0].sum():4.1f}% | {q[:, 2].sum() / q[:, 0].sum():+.3f}"); del X
    sets = {"T+P": TP, "T+P+S": np.c_[TP, sS], "T+P+R": np.c_[TP, sR], "S alone": sS}
    def fit(Z): return np.mean([G(max_iter=150, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=150, l2_regularization=5., max_features=.5, random_state=r).fit(Z[tr], y[tr]).predict_proba(Z)[:, 1] for r in range(6)], 0)
    with ThreadPoolExecutor(2) as ex: P = dict(zip(sets, ex.map(fit, sets.values())))
    say("\nJUDGE 2021-24: how well each one knows that the turn is real (AUC, 0.5 = coin)"); [say(f"  {k:8} {auc(y[te], p[te]):.4f}") for k, p in P.items()]
    D = M[te, 0].astype(int); u = np.unique(D); ix = {d: np.flatnonzero(D == d) for d in u}; rng = np.random.default_rng(0); B = []
    for _ in range(400): i = np.concatenate([ix[d] for d in rng.choice(u, len(u))]); yy = y[te][i]; a0, a1, a2 = (auc(yy, P[k][te][i]) for k in ("T+P", "T+P+S", "T+P+R")); B.append((a1 - a0, a1 - a2))
    B = np.array(B); lo = np.percentile(B, 2.5, 0); hi = np.percentile(B, 97.5, 0)
    for j, t in enumerate(("(a) S adds to T+P", "(b) S beats random traders")): say(f"{t}: {B[:, j].mean():+.4f} [{lo[j]:+.4f}, {hi[j]:+.4f}] -> {'PASS' if lo[j] > 0 else 'FAIL'}")
    say("\nreported: 1:10 trade, moments above the 2020 top-5% line, judged 2021-24 (trades | real turn% | 1:10 win% | mean R)")
    say(f"  {'every moment':8} {te.sum():5d} | {100 * y[te].mean():4.1f}% | {100 * np.mean(M[te, 4] > 8.5):4.1f}% | {M[te, 4].mean():+.3f}")
    for k, p in P.items(): j = te & (p >= np.quantile(p[va], .95)); say(f"  {k:12} {j.sum():5d} | {100 * y[j].mean():4.1f}% | {100 * np.mean(M[j, 4] > 8.5):4.1f}% | {M[j, 4].mean():+.3f}")
    open(os.path.join(H_, "stm_engine_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
