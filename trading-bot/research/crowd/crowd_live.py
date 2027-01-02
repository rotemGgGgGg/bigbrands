"""Rounds C2 / C3 - the crowd level, recomputed every 30 minutes (rules in RESULTS.md).
C3, on the PC with real volume (2-5 minutes):
    cd C:\\Users\\User\\bigbrands
    git pull
    cd trading-bot\\research
    python crowd\\crowd_live.py pc
C2, cloud:  python crowd/crowd_live.py <nq.pkl>"""
import sys, os, numpy as np
from itertools import product
from numba import njit, prange
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "prop")); import ftmo_lab as F
sys.path[:0] = [os.path.join(H, '..', 'dfr'), os.path.join(H, '..', 'loop')]
NS = 12
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def crowd(O, Hi, Lo, C, Vo, A, typ, med, half, base, G):
    """log prices in bp. -> distances in A to the level below / above, EDGE and Q80: array (day, slot, 4), nan when none"""
    n, M = C.shape; S = np.zeros(G); B = np.zeros(G); out = np.full((n, NS, 4), np.nan); dec = .5 ** (1 / half); prev = O[0, 0]
    for d in range(n):
        if d: S *= dec; B *= dec
        a = A[d]
        if not np.isfinite(a): prev = C[d, M - 1]; continue
        K = int(min(4 * med * a, 900)); f = np.zeros(K + 1)
        for k in range(1, K + 1): f[k] = np.exp(-.5 * (np.log(k / (med * a)) / .5) ** 2) / k
        f /= f.sum()
        for m in range(0, M, 5):
            if m >= 930 and m < 930 + 30 * NS and (m - 930) % 30 == 0:
                z = (m - 930) // 30; p = int(O[d, m] - base); lo, hi = int(.1 * a), int(1.5 * a); w = max(int(.1 * a), 3)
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
                    if lev > 0: out[d, z, side] = lev / a
                    if q8 >= lo: out[d, z, 2 + side] = q8 / a
            e = min(m + 5, M); h, l = prev, prev
            for q in range(m, e): h = max(h, Hi[d, q]); l = min(l, Lo[d, q])
            c = C[d, e - 1]; i0 = int(l - base); i1 = int(h - base)                    # crossed stops are gone
            x = int(prev - base) + 1
            while x >= i0: S[x] = 0; x -= 1
            x = int(prev - base) - 1
            while x <= i1: B[x] = 0; x += 1
            # entries of these five minutes
            back = C[d, max(e - 16, 0)]; sz = (h - l) if Vo[0, 0] < 0 else Vo[d, m:e].sum(); up = c > back; p = int(c - base); L = R = 0.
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
def trade(O, Hi, Lo, C, A, Ds, side, st, tg, fz):
    """Ds (day, slot) distance in A, valid 30 minutes from the slot's open; first touch of the day is faded. -> R per day per target"""
    n = len(Ds); r = np.full((n, len(tg)), np.nan)
    for d in range(n):
        s = st * A[d]; L = np.nan
        if not np.isfinite(s): continue
        for m in range(930, 930 + 30 * NS):
            if m == 930 or ((m - 930) % 30 == 0 and not fz): L = O[d, m] - side * Ds[d, (m - 930) // 30] * A[d]
            if np.isfinite(L) and ((Lo[d, m] <= L) if side > 0 else (Hi[d, m] >= L)):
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
def control(O, Hi, Lo, C, A, D, P, st, tg, mask, fz):
    """D distances in A (day, 2); P permutations. -> mean R and win rate per permutation and target"""
    k = len(P); out = np.zeros((k, len(tg), 2))
    for j in prange(k):
        a = trade(O, Hi, Lo, C, A, D[P[j], :, 0], 1, st, tg, fz); b = trade(O, Hi, Lo, C, A, D[P[j], :, 1], -1, st, tg, fz)
        for t in range(len(tg)):
            s = w = c = 0.
            for d in range(len(mask)):
                if mask[d]:
                    for v in (a[d, t], b[d, t]):
                        if np.isfinite(v): s += v; c += 1; w += v > tg[t] - 1.5
            out[j, t, 0] = s / max(c, 1); out[j, t, 1] = w / max(c, 1)
    return out


if __name__ == "__main__":
    PC = sys.argv[1] == "pc"
    if PC: import dfr_zones, rolls
    S = [s for s in (dfr_zones.load() if PC else F.sessions(sys.argv[1])) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S)      # 2025-26 locked
    O, Hi, Lo, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc")
    Vo = np.array([s["v"] for s in S], float) if PC else -np.ones((n, 1))
    if PC:                                                                     # contract rolls: take the gap out
        g = rolls.gaps("NQ", S); sh = np.cumsum([0.] + [O[i, 0] - C[i - 1, -1] if S[i]["d"] in g else 0. for i in range(1, n)])[:, None]; O, Hi, Lo, C = O - sh, Hi - sh, Lo - sh, C - sh
    rg = Hi.max(1) - Lo.min(1)
    A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)]); base = Lo.min() - 1500; G = int(Hi.max() - base + 1500)
    TG = np.array([10., 20., 30.]); a, b = (yr >= 2015) & (yr <= 2020) & (np.arange(n) > 60), yr >= 2021; ST = .05; rng = np.random.default_rng(1); ok = np.isfinite(A)
    say(f"{n} days {S[0]['d'].date()} .. {S[-1]['d'].date()} (2025-26 locked) | median stop {np.nanmedian(ST * A):.1f} bp, 2021-24 {np.nanmedian(ST * A[b]):.1f} bp")
    V = {}
    for typ, med, half in product((0, 1, 2), (.3, .6, 1.), (1, 5, 20)):
        L = crowd(O, Hi, Lo, C, Vo, A, typ, med, half, base, G)
        for nm, c in (("EDGE", 0), ("Q80", 2)): V[(("chase", "fade", "both")[typ], med, half, nm)] = L[:, :, c:c + 2]
    def score(l, st, mask):
        r = np.vstack([trade(O, Hi, Lo, C, A, l[:, :, 0], 1, st, TG, FZ)[mask], trade(O, Hi, Lo, C, A, l[:, :, 1], -1, st, TG, FZ)[mask]]); r = r[np.isfinite(r[:, 0])]
        return len(r), r.mean(0), (r > TG - 1.5).mean(0), r
    P0 = np.zeros((200, n), np.int64)
    for j in range(200): P0[j] = np.arange(n); P0[j][a] = rng.permutation(np.flatnonzero(a)); P0[j][b] = rng.permutation(np.flatnonzero(b))
    for FZ in (True, False):
        say(f"\n===== {'FROZEN at 09:30' if FZ else 'MOVING every 30 minutes'} =====")
        res = []
        for k, l in V.items():
            D = l; ca = control(O, Hi, Lo, C, A, D, P0, ST, TG, a, FZ); res.append((k, score(l, ST, a), ca, D))
        full = len(res); res = [r for r in res if r[1][0] >= 600]
        if not res: say('no setting trades twice a week -> FAIL'); continue
        res.sort(key=lambda r: -r[1][1][0]); top = np.max([r[2][:, 0, 0] for r in res], axis=0)
        say(f"\nBEST FIVE of {len(res)} that trade twice a week on 2015-20 (trades | win% and mean R at 1:10 | control mean)")
        for k, s, ca, _ in res[:5]: say(f"  {str(k):30} {s[0]:5d} | {100 * s[2][0]:4.1f}% {s[1][0]:+.3f} | {100 * ca[:, 0, 1].mean():4.1f}% {ca[:, 0, 0].mean():+.3f}")
        k, s, ca, D = res[0]; pa = s[1][0] > np.percentile(top, 95); say(f"best of these in the control: mean {top.mean():+.3f}, 95th {np.percentile(top, 95):+.3f} -> (a) {'PASS' if pa else 'FAIL'}")
        cb = control(O, Hi, Lo, C, A, D, P0, ST, TG, b, FZ); s = score(V[k], ST, b); say(f"\nJUDGE 2021-24, {k}: {s[0]} trades")
        for t, g in enumerate(TG): say(f"  1:{g:.0f}: win {100 * s[2][t]:4.1f}% (control {100 * cb[:, t, 1].mean():4.1f}%, 95th {100 * np.percentile(cb[:, t, 1], 95):4.1f}%) | mean {s[1][t]:+.3f} R (control {cb[:, t, 0].mean():+.3f}, 95th {np.percentile(cb[:, t, 0], 95):+.3f})")
        pb = s[2][0] > np.percentile(cb[:, 0, 1], 95) and s[1][0] > np.percentile(cb[:, 0, 0], 95); pc = s[1][0] > 0; say(f"(b) {'PASS' if pb else 'FAIL'} (c) {'PASS' if pc else 'FAIL'}")
        z = [(score(V[r[0]], ST, b), control(O, Hi, Lo, C, A, r[3], P0[:60], ST, TG, b, FZ)) for r in res]; e = np.array([x[0][1][0] - x[1][:, 0, 0].mean() for x in z])
        say(f"\nall of them on 2021-24 against their own control at 1:10: {100 * np.mean(e > 0):.0f}% better, mean edge {e.mean():+.3f} R; 2015-20 edge {np.mean([r[1][1][0] - r[2][:, 0, 0].mean() for r in res]):+.3f} R")
        for st in (.03, .1, .15): x = score(V[k], st, b); y = control(O, Hi, Lo, C, A, D, P0[:60], st, TG, b, FZ); say(f"  stop {st} A, 1:10: win {100 * x[2][0]:.1f}% vs {100 * y[:, 0, 1].mean():.1f}% | {x[1][0]:+.3f} R vs {y[:, 0, 0].mean():+.3f}")
    open(os.path.join(H, "crowd_live_pc_results.txt" if PC else "crowd_live_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
