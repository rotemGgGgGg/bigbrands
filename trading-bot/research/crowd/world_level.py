"""Round W1 - the world level (rules in RESULTS.md).  python crowd/world_level.py <nq.pkl> <panel.pkl from world_panel.py>"""
import sys, os, numpy as np, pandas as pd
from itertools import product
from numba import njit, prange
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "prop")); import ftmo_lab as F
OUT = []; TG = np.array([10., 20., 30.])
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def one(Hi, Lo, C, d, m, L, side, s, tg, out):
    adv = (Lo[d, m] - L) if side > 0 else (L - Hi[d, m])
    for t in range(len(tg)):
        x = -1.
        if adv > -s:
            x = (C[d, 1315] - L) * side / s
            for q in range(m + 1, 1316):
                if ((Lo[d, q] - L) if side > 0 else (L - Hi[d, q])) <= -s: x = -1.; break
                if ((Hi[d, q] - L) if side > 0 else (L - Lo[d, q])) >= tg[t] * s: x = tg[t]; break
        out[t] = x - 1. / s


@njit(cache=True)
def touches(Hi, Lo, C, A, fair, sg, k):
    """-> rows day, minute, side, line, distance from the last close in A"""
    R = []
    for d in range(len(C)):
        for side in (1, -1):
            for m in range(945, 1290):
                L = fair[d, m - 1] - side * k * sg[d, m - 1]
                if np.isfinite(L) and np.isfinite(A[d]) and (C[d, m - 1] - L) * side > 0 and ((Lo[d, m] <= L) if side > 0 else (Hi[d, m] >= L)):
                    R.append((float(d), float(m), float(side), L, (C[d, m - 1] - L) * side / A[d])); break
    return np.array(R) if R else np.zeros((0, 5))


@njit(parallel=True, cache=True)
def real(Hi, Lo, C, A, T, st, tg, late):
    r = np.zeros((len(T), len(tg) + 2))
    for j in prange(len(T)):
        d, m, sd, L = int(T[j, 0]), int(T[j, 1]), int(T[j, 2]), T[j, 3]
        if late: L = C[d, m]; m += 1
        one(Hi, Lo, C, d, m, L, sd, st * A[d], tg, r[j, :len(tg)])
        for q, h in ((0, 30), (1, 60)): r[j, len(tg) + q] = (C[d, min(m + h, 1315)] - L) * sd / A[d]
    return r


@njit(parallel=True, cache=True)
def control(Hi, Lo, C, A, T, days, st, tg, N):
    """N draws per trade from the other days where the same resting order would have filled in the same minute after a move the same way"""
    n = len(T); g = len(tg); out = np.full((n, N, g + 2), np.nan)
    for j in prange(n):
        m, sd, off = int(T[j, 1]), int(T[j, 2]), T[j, 4]; W = np.zeros((len(days), g + 2)); c = 0
        for d in days:
            if d == int(T[j, 0]): continue
            L = C[d, m - 1] - sd * off * A[d]
            if (C[d, m - 1] - C[d, m - 16]) * sd < 0 and ((Lo[d, m] <= L) if sd > 0 else (Hi[d, m] >= L)):
                one(Hi, Lo, C, d, m, L, sd, st * A[d], tg, W[c, :g])
                for q, h in ((0, 30), (1, 60)): W[c, g + q] = (C[d, min(m + h, 1315)] - L) * sd / A[d]
                c += 1
        if c:
            np.random.seed(j)
            for i in range(N): out[j, i] = W[np.random.randint(0, c)]
    return out


if __name__ == "__main__":
    S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; n = len(S); yr = np.array([s["d"].year for s in S]); dd = pd.DatetimeIndex([s["d"] for s in S])
    Hi, Lo, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "hlc"); rg = Hi.max(1) - Lo.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)])
    P = np.log(pd.read_pickle(sys.argv[2]).ffill()) * 1e4; names = ["SPXUSD", "GRXEUR", "USDJPY", "EURUSD", "XAUUSD", "WTIUSD"]
    t = (dd.values[:, None] - np.timedelta64(6, "h") + np.arange(1380) * np.timedelta64(1, "m")).ravel(); ix = P.index.searchsorted(t, side="right") - 1
    X = np.nan_to_num(np.where(ix[:, None] >= 0, P[names].values[ix], np.nan)).reshape(n, 1380, 6); gap = np.r_[9, np.diff(dd.values).astype("timedelta64[D]").astype(int)]
    say(f"{n} days {dd[0].date()} .. {dd[-1].date()} (2025-26 locked)")
    V = {}; five = np.arange(840, 1320, 5); r5 = lambda Z: Z[:, five + 4] - Z[:, five - 1]
    yN, xN = r5(C), r5(X); a, b = (yr <= 2020) & (np.arange(n) > 45), yr >= 2021
    for bn, cols in (("S&P", [0]), ("all six", range(6))):
        cols = list(cols); B = np.full((n, len(cols)), np.nan)
        for d in range(20, n):
            u = xN[d - 20:d][:, :, cols].reshape(-1, len(cols)); v = yN[d - 20:d].ravel(); G = u.T @ u; B[d] = np.linalg.solve(G + np.diag(.02 * np.diag(G) + 1e-6), u.T @ v)
        if len(cols) > 1: say("average beta 2021-24: " + ", ".join(f"{names[c]} {z:+.2f}" for c, z in zip(cols, np.nanmean(B[b], 0))))
        for an in ("yesterday 16:00", "09:30"):
            if an == "09:30": n0, x0 = C[:, 929], X[:, 929]
            else: n0 = np.r_[np.nan, C[:-1, 1319]]; x0 = np.vstack([X[:1, 0] * np.nan, X[:-1, 1319]]); n0[gap > 4] = np.nan
            fair = n0[:, None] + np.einsum("dmc,dc->dm", X[:, :, cols] - x0[:, None], B[:, :]) if len(cols) > 1 else n0[:, None] + (X[:, :, 0] - x0[:, None, 0]) * B
            e = C - fair; sg = np.sqrt(pd.DataFrame(e ** 2).rolling(20, min_periods=15).mean().shift(1).values)
            for k in (1., 1.5, 2., 2.5): V[(bn, an, k)] = touches(Hi, Lo, C, A, fair, sg, k)
    res = []; da, db = np.flatnonzero(a & np.isfinite(A)), np.flatnonzero(b)
    for k, T in V.items():
        Ta = T[a[T[:, 0].astype(int)]]; r = real(Hi, Lo, C, A, Ta, .05, TG, False); c = control(Hi, Lo, C, A, Ta, da, .05, TG, 200); res.append((k, len(Ta), r, np.nanmean(c, 0), np.nanmean(c[:, :, 0] > 8.5)))
    res.sort(key=lambda r: -r[2][:, 0].mean()); say("\n2015-20 (trades | win% and mean R at 1:10 | control win%, mean | drift 60 min, control, in A)")
    for k, m, r, c, w in res: say(f"  {str(k):38} {m:5d} | {100 * np.mean(r[:, 0] > 8.5):4.1f}% {r[:, 0].mean():+.3f} | {100 * w:4.1f}% {c[:, 0].mean():+.3f} | {r[:, 4].mean():+.3f} {c[:, 4].mean():+.3f}")
    el = [r for r in res if r[1] >= 600]; top = np.max([r[3][:, 0] for r in el], 0); k = el[0][0]; pa = el[0][2][:, 0].mean() > np.percentile(top, 95)
    say(f"chosen {k}; control's best of {len(el)}: 95th {np.percentile(top, 95):+.3f} -> (a) {'PASS' if pa else 'FAIL'}")
    T = V[k]; T = T[b[T[:, 0].astype(int)]]; r = real(Hi, Lo, C, A, T, .05, TG, False); c = control(Hi, Lo, C, A, T, db, .05, TG, 200); m = np.nanmean(c, 0); say(f"\nJUDGE 2021-24: {len(T)} trades, {len(T) / 4:.0f} a year")
    for i, g in enumerate(TG):
        w = np.nanmean(np.where(np.isfinite(c[:, :, i]), c[:, :, i] > g - 1.5, np.nan), 0); say(f"  1:{g:.0f}: win {100 * np.mean(r[:, i] > g - 1.5):4.1f}% (control {100 * w.mean():4.1f}%, 95th {100 * np.percentile(w, 95):4.1f}%) | mean {r[:, i].mean():+.3f} R (control {m[:, i].mean():+.3f}, 95th {np.percentile(m[:, i], 95):+.3f})")
        if not i: pb = np.mean(r[:, 0] > 8.5) > np.percentile(w, 95) and r[:, 0].mean() > np.percentile(m[:, 0], 95)
    lt = real(Hi, Lo, C, A, T, .05, TG, True)[:, 0].mean(); say(f"  drift in A: 30 min {r[:, 3].mean():+.3f} (control {m[:, 3].mean():+.3f}), 60 min {r[:, 4].mean():+.3f} (control {m[:, 4].mean():+.3f}, 95th {np.percentile(m[:, 4], 95):+.3f})")
    say(f"(b) {'PASS' if pb else 'FAIL'} (c) {'PASS' if r[:, 0].mean() > 0 else 'FAIL'} (d) one minute late {lt:+.3f} R {'PASS' if lt > 0 else 'FAIL'}")
    say("\nreported: wider stops, 2021-24, chosen setting (win% | mean R | control mean)")
    for st, g in ((.1, 10.), (.1, 5.), (.15, 5.), (.25, 3.)):
        q = np.array([g]); x = real(Hi, Lo, C, A, T, st, q, False)[:, 0]; y = control(Hi, Lo, C, A, T, db, st, q, 60)[:, :, 0]; say(f"  stop {st} A, 1:{g:.0f}: {100 * np.mean(x > g - 1.5):4.1f}% | {x.mean():+.3f} | {np.nanmean(y):+.3f}, 95th {np.percentile(np.nanmean(y, 0), 95):+.3f}")
    say("\nall 16 on 2021-24, 1:10 mean R minus control (not used for choosing)")
    for kk in V:
        T = V[kk]; T = T[b[T[:, 0].astype(int)]]; x = real(Hi, Lo, C, A, T, .05, TG, False); y = control(Hi, Lo, C, A, T, db, .05, TG, 60); say(f"  {str(kk):38} {len(T):5d} | {x[:, 0].mean():+.3f} | {x[:, 0].mean() - np.nanmean(y[:, :, 0]):+.3f} | 60 min {x[:, 4].mean() - np.nanmean(y[:, :, 4]):+.3f} A")
    open(os.path.join(H, "world_level_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
