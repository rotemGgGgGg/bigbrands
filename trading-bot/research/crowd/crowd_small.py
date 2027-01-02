"""Round C1 (rules in RESULTS.md).  python crowd/crowd_small.py <nq.pkl>"""
import sys, os, numpy as np
from itertools import product
from numba import njit, prange
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "prop")); import ftmo_lab as F
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def crowd(O, Hi, Lo, C, A, typ, med, half, base, G):
    """log prices in bp. -> levels below / above at 09:30 per day for EDGE and Q80: array (day, 4) in bp, nan when none"""
    n, M = C.shape; S = np.zeros(G); B = np.zeros(G); out = np.full((n, 4), np.nan); dec = .5 ** (1 / half); prev = O[0, 0]
    for d in range(n):
        if d: S *= dec; B *= dec
        a = A[d]
        if not np.isfinite(a): prev = C[d, M - 1]; continue
        K = int(min(4 * med * a, 900)); f = np.zeros(K + 1)
        for k in range(1, K + 1): f[k] = np.exp(-.5 * (np.log(k / (med * a)) / .5) ** 2) / k
        f /= f.sum()
        for m in range(0, M, 5):
            if m == 930:
                p = int(O[d, 930] - base); lo, hi = int(.1 * a), int(1.5 * a); w = max(int(.1 * a), 3)
                for side in (0, 1):
                    X = S if side == 0 else B; sg = -1 if side == 0 else 1; tot = 0.; best = 0.; lev = -1
                    for k in range(lo, hi):
                        i, j = 0., 0.
                        if k == lo:
                            for q in range(w): i += X[p + sg * (k - q)]; j += X[p + sg * (k + 1 + q)]
                            ri, rj = i, j
                        else:
                            ri += X[p + sg * k] - X[p + sg * (k - w)]; rj += X[p + sg * (k + w)] - X[p + sg * k]
                        if ri - rj > best: best = ri - rj; lev = k
                    for k in range(1, hi): tot += X[p + sg * k]
                    c = 0.; q8 = -1
                    for k in range(1, hi):
                        c += X[p + sg * k]
                        if c >= .8 * tot and tot > 0: q8 = k; break
                    if lev > 0: out[d, side] = p + sg * lev + base
                    if q8 >= lo: out[d, 2 + side] = p + sg * q8 + base
            e = min(m + 5, M); h, l = prev, prev
            for q in range(m, e): h = max(h, Hi[d, q]); l = min(l, Lo[d, q])
            c = C[d, e - 1]; i0 = int(l - base); i1 = int(h - base)                    # crossed stops are gone
            x = int(prev - base) + 1
            while x >= i0: S[x] = 0; x -= 1
            x = int(prev - base) - 1
            while x <= i1: B[x] = 0; x += 1
            # entries of these five minutes
            back = C[d, max(e - 16, 0)]; sz = h - l; up = c > back; p = int(c - base); L = R = 0.
            if typ == 2: L = R = .5 * sz
            elif (typ == 0) == up: L = sz
            else: R = sz
            if L > 0:
                for k in range(1, K + 1): S[p - k] += L * f[k]
            if R > 0:
                for k in range(1, K + 1): B[p + k] += R * f[k]
            prev = c
    return out


@njit(cache=True)
def trade(O, Hi, Lo, C, A, lev, side, st, tg):
    """first touch of each day's level, faded. -> R per day per target (nan = no trade)"""
    n = len(lev); r = np.full((n, len(tg)), np.nan)
    for d in range(n):
        L = lev[d]; s = st * A[d]
        if not np.isfinite(L) or not np.isfinite(s) or (O[d, 930] - L) * side <= 0: continue
        for m in range(930, 1290):
            if (Lo[d, m] <= L) if side > 0 else (Hi[d, m] >= L):
                adv = (Lo[d, m] - L) if side > 0 else (L - Hi[d, m])
                for t in range(len(tg)):
                    x = -1.
                    if adv > -s:
                        x = (C[d, 1315] - L) * side / s
                        for q in range(m + 1, 1316):
                            if ((Lo[d, q] - L) if side > 0 else (L - Hi[d, q])) <= -s: x = -1.; break
                            if ((Hi[d, q] - L) if side > 0 else (L - Lo[d, q])) >= tg[t] * s: x = tg[t]; break
                    r[d, t] = x - 1. / s
                break
    return r


@njit(parallel=True, cache=True)
def control(O, Hi, Lo, C, A, D, P, st, tg, mask):
    """D distances in A (day, 2); P permutations. -> mean R and win rate per permutation and target"""
    k = len(P); out = np.zeros((k, len(tg), 2))
    for j in prange(k):
        lo = O[:, 930] - D[P[j], 0] * A; hi = O[:, 930] + D[P[j], 1] * A
        a = trade(O, Hi, Lo, C, A, lo, 1, st, tg); b = trade(O, Hi, Lo, C, A, hi, -1, st, tg)
        for t in range(len(tg)):
            s = w = c = 0.
            for d in range(len(mask)):
                if mask[d]:
                    for v in (a[d, t], b[d, t]):
                        if np.isfinite(v): s += v; c += 1; w += v > tg[t] - 1.5
            out[j, t, 0] = s / max(c, 1); out[j, t, 1] = w / max(c, 1)
    return out


if __name__ == "__main__":
    S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S)      # 2025-26 locked
    O, Hi, Lo, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = Hi.max(1) - Lo.min(1)
    A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)]); base = Lo.min() - 1500; G = int(Hi.max() - base + 1500)
    TG = np.array([10., 20., 30.]); a, b = (yr <= 2020) & (np.arange(n) > 60), yr >= 2021; ST = .05; rng = np.random.default_rng(1); ok = np.isfinite(A)
    say(f"{n} days {S[0]['d'].date()} .. {S[-1]['d'].date()} (2025-26 locked) | median stop {np.nanmedian(ST * A):.1f} bp, 2021-24 {np.nanmedian(ST * A[b]):.1f} bp")
    V = {}
    for typ, med, half in product((0, 1, 2), (.3, .6, 1.), (1, 5, 20)):
        L = crowd(O, Hi, Lo, C, A, typ, med, half, base, G)
        for nm, c in (("EDGE", 0), ("Q80", 2)): V[(("chase", "fade", "both")[typ], med, half, nm)] = L[:, c:c + 2]
    def score(l, st, mask):
        r = np.vstack([trade(O, Hi, Lo, C, A, l[:, 0], 1, st, TG)[mask], trade(O, Hi, Lo, C, A, l[:, 1], -1, st, TG)[mask]]); r = r[np.isfinite(r[:, 0])]
        return len(r), r.mean(0), (r > TG - 1.5).mean(0), r
    P0 = np.zeros((200, n), np.int64)
    for j in range(200): P0[j] = np.arange(n); P0[j][a] = rng.permutation(np.flatnonzero(a)); P0[j][b] = rng.permutation(np.flatnonzero(b))
    res = []
    for k, l in V.items():
        D = np.c_[(O[:, 930] - l[:, 0]) / A, (l[:, 1] - O[:, 930]) / A]; ca = control(O, Hi, Lo, C, A, D, P0, ST, TG, a); res.append((k, score(l, ST, a), ca, D))
    res.sort(key=lambda r: -r[1][1][0]); top = np.max([r[2][:, 0, 0] for r in res], axis=0)
    say("\nBEST FIVE of 54 on 2015-20 (trades | win% and mean R at 1:10 | control mean)")
    for k, s, ca, _ in res[:5]: say(f"  {str(k):30} {s[0]:5d} | {100 * s[2][0]:4.1f}% {s[1][0]:+.3f} | {100 * ca[:, 0, 1].mean():4.1f}% {ca[:, 0, 0].mean():+.3f}")
    k, s, ca, D = res[0]; pa = s[1][0] > np.percentile(top, 95); say(f"best of 54 in the control: mean {top.mean():+.3f}, 95th {np.percentile(top, 95):+.3f} -> (a) {'PASS' if pa else 'FAIL'}")
    cb = control(O, Hi, Lo, C, A, D, P0, ST, TG, b); s = score(V[k], ST, b); say(f"\nJUDGE 2021-24, {k}: {s[0]} trades")
    for t, g in enumerate(TG): say(f"  1:{g:.0f}: win {100 * s[2][t]:4.1f}% (control {100 * cb[:, t, 1].mean():4.1f}%, 95th {100 * np.percentile(cb[:, t, 1], 95):4.1f}%) | mean {s[1][t]:+.3f} R (control {cb[:, t, 0].mean():+.3f}, 95th {np.percentile(cb[:, t, 0], 95):+.3f})")
    pb = s[2][0] > np.percentile(cb[:, 0, 1], 95) and s[1][0] > np.percentile(cb[:, 0, 0], 95); pc = s[1][0] > 0; say(f"(b) {'PASS' if pb else 'FAIL'} (c) {'PASS' if pc else 'FAIL'}")
    z = [(score(V[r[0]], ST, b), control(O, Hi, Lo, C, A, r[3], P0[:60], ST, TG, b)) for r in res]; e = np.array([x[0][1][0] - x[1][:, 0, 0].mean() for x in z])
    say(f"\nall 54 on 2021-24 against their own control at 1:10: {100 * np.mean(e > 0):.0f}% better, mean edge {e.mean():+.3f} R; 2015-20 edge {np.mean([r[1][1][0] - r[2][:, 0, 0].mean() for r in res]):+.3f} R")
    for st in (.03, .1, .15): x = score(V[k], st, b); y = control(O, Hi, Lo, C, A, D, P0[:60], st, TG, b); say(f"  stop {st} A, 1:10: win {100 * x[2][0]:.1f}% vs {100 * y[:, 0, 1].mean():.1f}% | {x[1][0]:+.3f} R vs {y[:, 0, 0].mean():+.3f}")
    open(os.path.join(H, "crowd_small_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
