"""Round S3 - the broken man (rules in RESULTS.md).  python crowd/broken.py <nq.pkl> <spx.pkl>"""
import sys, os, numpy as np
from itertools import product
from numba import njit, prange
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import stm_engine as E; F = E.F; OUT = []; TG = np.array([10., 20., 30.])
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def confluence(H, L, C, sh, sl, a):
    """-> Z[minute, side, k]: k 0 always, 1 inside a higher FVG, 2 SMT, 3 both, 4 after a liquidity grab; closed candles only"""
    Z = np.zeros((1380, 2, 5), np.bool_); Z[:, :, 0] = True
    for z in (0, 1):
        h, l, c = (H, L, C) if z == 0 else (-L, -H, -C); s = sl if z == 0 else -sh
        for t in (15, 60):
            for b in range(2, 1380 // t):
                bot = h[(b - 2) * t:(b - 1) * t].max(); top = l[b * t:(b + 1) * t].min()
                if top - bot < .02 * a: continue
                touch = -99
                for m in range((b + 1) * t, 1320):
                    if c[m] < bot: break
                    if l[m] <= top: touch = m
                    if m - touch <= 10: Z[m, z, 1] = True
        for m in range(400, 1320):
            n0, n1 = l[m - 90:m - 30].min(), l[m - 30:m + 1].min(); s0, s1 = s[m - 90:m - 30].min(), s[m - 30:m + 1].min()
            if np.isfinite(s0): Z[m, z, 2] = (n1 < n0) != (s1 < s0)
            g = l[m - 150:m - 30].min(); Z[m, z, 4] = n1 < g and c[m] > g
        Z[:, z, 3] = Z[:, z, 1] & Z[:, z, 2]
    return Z


@njit(cache=True)
def trade(H, L, m, sd, p, R, g, lim):
    """-> exit minute, +1 win / -1 loss / 0 open at 16:00"""
    st = p - sd * R; tg = p + sd * g * R
    if lim and ((L[m] <= st) if sd > 0 else (H[m] >= st)): return m, -1
    for q in range(m + 1, 1320):
        if (L[q] <= st) if sd > 0 else (H[q] >= st): return q, -1
        if (H[q] >= tg) if sd > 0 else (L[q] <= tg): return q, 1
    return 1320, 0


@njit(cache=True)
def people(O, H, L, C, SH, SL, A, rand, X, Q, d):
    a = A[d]; W = ((480, 1290), (930, 1290), (930, 1020), (960, 1020))
    if not np.isfinite(a): return
    ev, N = E.events(O[d], H[d], L[d], C[d], H[d - 1, 930:1320].max(), L[d - 1, 930:1320].min(), a); Z = confluence(H[d], L[d], C[d], SH[d], SL[d], a); np.random.seed(d)
    for k in range(E.NT):
        nk = N[k]
        if nk == 0: continue
        ok = np.zeros((nk, 5), np.bool_)
        for i in range(nk):
            m = int(ev[k, i, 0]); ok[i] = Z[max(m - 1, 0), 0 if ev[k, i, 1] > 0 else 1]
            if rand: m = min(m + np.random.randint(10, 91), 1289); r = ev[k, i, 2] - ev[k, i, 3]; E.row(ev, k, i, m, ev[k, i, 1], C[d, m], C[d, m] - r, 0.)
        o = np.argsort(ev[k, :nk, 0], kind="mergesort")
        for w in range(4):
            for cf in range(5):
                for flip in (0, 1):
                    for brk in (2, 3):
                        for burn in (2, 3):
                            free = 0; run = 0; last = 0.
                            for j in range(nk):
                                i = o[j]; m = int(ev[k, i, 0]); sd = ev[k, i, 1]
                                if m >= W[w][1]: break
                                if m < W[w][0] or m < free or not ok[i, cf]: continue
                                p = ev[k, i, 2]; R = max((p - ev[k, i, 3]) * sd, .03 * a); q, res = trade(H[d], L[d], m, sd, p, R, 2., ev[k, i, 4] > 0); free = q + 1; Q[d, 0] += 1; Q[d, 1] += res > 0
                                if res >= 0: run = 0; continue
                                run = run + 1 if sd == last else 1; last = sd
                                if run < brk: continue
                                Q[d, 2] += 1; s = sd; lost = 0; dead = False      # he is broken now
                                while True:
                                    m = q + 3; s = -s if flip else s
                                    if m >= 1290: break
                                    q, res = trade(H[d], L[d], m, s, C[d, m], R, 2., False); Q[d, 3] += 1; Q[d, 4] += res > 0
                                    if res >= 0: break
                                    lost += 1
                                    if lost == burn: dead = True; break
                                free = q + 1; run = 0
                                if dead: X[d, q, 0 if s > 0 else 1, flip] += 1; Q[d, 5] += 1; break


@njit(parallel=True, cache=True)
def engine(O, H, L, C, SH, SL, A, rand):
    n = len(O); X = np.zeros((n, 1380, 2, 2)); Q = np.zeros((n, 6))
    for d in prange(1, n): people(O, H, L, C, SH, SL, A, rand, X, Q, d)
    return X, Q


@njit(cache=True)
def result(O, H, L, C, a, d, m, sd, st, tg, out):
    """enter at the open of minute m"""
    p = O[d, m]; s = st * a
    for t in range(len(tg)):
        x = (C[d, 1315] - p) * sd / s
        for q in range(m, 1316):
            if ((L[d, q] - p) if sd > 0 else (p - H[d, q])) <= -s: x = -1.; break
            if ((H[d, q] - p) if sd > 0 else (p - L[d, q])) >= tg[t] * s: x = tg[t]; break
        out[t] = x - 1. / s


@njit(parallel=True, cache=True)
def evaluate(O, H, L, C, A, T, days, st, tg, N, late):
    """T rows: day, signal minute, side. -> own results and N control draws per trade"""
    n = len(T); g = len(tg); r = np.zeros((n, g)); K = np.full((n, N, g), np.nan)
    for j in prange(n):
        d, m, sd = int(T[j, 0]), int(T[j, 1]), T[j, 2]; result(O, H, L, C, A[d], d, m + 1 + late, sd, st, tg, r[j])
        if N:
            mv = (C[d, m] - C[d, m - 60]) / A[d]; x = np.zeros(len(days))
            for i in range(len(days)): e = days[i]; x[i] = 1e9 if e == d else abs((C[e, m] - C[e, m - 60]) / A[e] - mv)
            near = np.argsort(x)[:40]; np.random.seed(j + 7)
            for i in range(N): e = days[near[np.random.randint(0, 40)]]; result(O, H, L, C, A[e], e, m + 1, sd, st, tg, K[j, i])
    return r, K


def signals(X, flip, w, lv):
    """first minute of the day and side on which the finished accounts of the last w minutes reach the level -> day, minute, side of the finished (+1 longs)"""
    c = np.cumsum(X[:, :, :, flip], 1); b = c.copy(); b[:, w:] -= c[:, :-w]; T = []
    for z in (0, 1):
        pk = b[:, 945:1260, z].max(1)
        for d in range(75, len(b)):
            th = max(np.quantile(pk[d - 60:d], lv), 1); i = np.flatnonzero(b[d, 945:1260, z] >= th)
            if len(i): T.append((d, 945 + i[0], 1. if z == 0 else -1.))
    return np.array(T)


if __name__ == "__main__":
    P = {s["d"]: s for s in F.sessions(sys.argv[2]) if s["d"].year <= 2024}; S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S); nan = np.full(1380, np.nan)
    O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); SH, SL = (1e4 * np.log(np.array([P[s["d"]][k] if s["d"] in P else nan for s in S])) for k in "hl"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)])
    da, db = np.flatnonzero((yr <= 2020) & np.isfinite(A)), np.flatnonzero(yr >= 2021); say(f"{n} days 2015-24, S&P present on {100 * np.mean([s['d'] in P for s in S]):.0f}% (2025-26 not read)")
    for who in ("ICT", "RANDOM MINUTES"):
        X, Q = engine(O, H, L, C, SH, SL, A, who != "ICT"); q = Q.sum(0); say(f"\n===== {who}: {q[0] / 1e6:.1f} million calm trades, {100 * q[1] / q[0]:.1f}% win at 1:2 | broke {q[2] / 1e6:.2f} million times | revenge trades {q[3] / 1e6:.2f} million, {100 * q[4] / q[3]:.1f}% win | accounts finished {q[5] / 1e6:.2f} million =====")
        R = []
        for flip, w, lv in product((0, 1), (5, 15), (.5, .8)):
            T0 = signals(X, flip, w, lv)
            for dr, st in product((1, -1), (.05, .1)):
                T = T0.copy(); T[:, 2] *= dr; Ta = T[yr[T[:, 0].astype(int)] <= 2020]; r, K = evaluate(O, H, L, C, A, Ta, da, st, TG, 200, 0); R.append((("same", "flip")[flip], w, lv, "AGAINST" if dr > 0 else "WITH", st, r, np.nanmean(K[:, :, 0], 0), T))
        R = [x for x in R if len(x[5]) >= 300]; R.sort(key=lambda x: -x[5][:, 0].mean()); top = np.max([x[6] for x in R], 0); say("2015-20, best five (trades | 1:10 win | mean R | control)")
        for x in R[:5]: say(f"  {str(x[:5]):36} {len(x[5]):5d} | {100 * np.mean(x[5][:, 0] > 8.5):4.1f}% | {x[5][:, 0].mean():+.3f} | {x[6].mean():+.3f}")
        b = R[0]; m = b[5][:, 0].mean(); say(f"control's best of {len(R)}: 95th {np.percentile(top, 95):+.3f} -> (a) {'PASS' if m > np.percentile(top, 95) else 'FAIL'}")
        T = b[7]; T = T[yr[T[:, 0].astype(int)] >= 2021]; r, K = evaluate(O, H, L, C, A, T, db, b[4], TG, 200, 0); lt = evaluate(O, H, L, C, A, T, db, b[4], TG, 0, 1)[0][:, 0].mean(); say(f"JUDGE 2021-24, {b[:5]}: {len(T)} trades, {len(T) / 208:.1f} a week")
        for i, g in enumerate(TG):
            kw, kr = (K[:, :, i] > g - 1.5).mean(0), K[:, :, i].mean(0); say(f"  1:{g:.0f}: win {100 * np.mean(r[:, i] > g - 1.5):4.1f}% (control {100 * kw.mean():4.1f}%, 95th {100 * np.percentile(kw, 95):4.1f}%) | mean {r[:, i].mean():+.3f} R (control {kr.mean():+.3f}, 95th {np.percentile(kr, 95):+.3f})")
            if not i: pb = np.mean(r[:, 0] > 8.5) > np.percentile(kw, 95) and r[:, 0].mean() > np.percentile(kr, 95)
        say(f"(b) {'PASS' if pb else 'FAIL'} (c) {'PASS' if r[:, 0].mean() > 0 else 'FAIL'} (d) one minute late {lt:+.3f} {'PASS' if lt > 0 else 'FAIL'}")
        say("all on 2021-24, 1:10 (trades | win | mean R | minus control) - not used for choosing")
        for x in sorted(R, key=lambda x: str(x[:5])):
            T = x[7]; T = T[yr[T[:, 0].astype(int)] >= 2021]; r, K = evaluate(O, H, L, C, A, T, db, x[4], TG[:1], 60, 0)
            if who == "ICT": say(f"  {str(x[:5]):36} {len(T):5d} | {100 * np.mean(r > 8.5):4.1f}% | {r.mean():+.3f} | {r.mean() - K.mean():+.3f}   (2015-20 minus control {x[5][:, 0].mean() - x[6].mean():+.3f})")
    open(os.path.join(H_, "broken_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
