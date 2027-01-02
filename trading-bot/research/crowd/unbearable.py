"""Round S5 - what S cannot do (rules in RESULTS.md).  python crowd/unbearable.py <nq.pkl>"""
import sys, os, numpy as np
from numba import njit, prange
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import stm_engine as E; F = E.F; OUT = []; NE = 50; ST = np.array([.05, .1, .2]); EX = np.array([1., 2., 3., 5., 10., 20., 1e9])
NAMES = [f"{f} #{i}" for i, f in enumerate(E.FAM)] + ["leaves usual move x1", "leaves usual move x1.5", "leaves usual move x2"]
def say(x=""): print(x, flush=True); OUT.append(x)


@njit(cache=True)
def day(O, H, L, C, A, U, X, d):
    """X[entry, day, stop, exit, own / opposite side] in R after cost; nan = no entry that day"""
    a = A[d]
    if not np.isfinite(a): return
    ev, n = E.events(O[d], H[d], L[d], C[d], H[d - 1, 930:1320].max(), L[d - 1, 930:1320].min(), a)
    for k in range(NE):
        m = -1; sd = 0.; p = 0.; lim = False
        if k < 47:
            for i in range(n[k]):
                if 935 <= ev[k, i, 0] < 1260: m = int(ev[k, i, 0]); sd = ev[k, i, 1]; p = ev[k, i, 2]; lim = ev[k, i, 4] > 0; break
        else:
            for q in range(944, 1260, 5):
                z = C[d, q] - O[d, 930]
                if np.isfinite(U[d, q]) and abs(z) > U[d, q] * (1. + .5 * (k - 47)): m = q; sd = 1. if z > 0 else -1.; p = C[d, q]; break
        if m < 0: continue
        for v in (0, 1):
            s = sd if v == 0 else -sd
            for j in range(3):
                R = ST[j] * a; cl = (C[d, 1315] - p) * s / R; stop = 9999; hit = np.full(6, 9999)
                if lim and ((L[d, m] - p) if s > 0 else (p - H[d, m])) <= -R: stop = m
                for q in range(m + 1, 1316):
                    if stop < 9999: break
                    if ((L[d, q] - p) if s > 0 else (p - H[d, q])) <= -R: stop = q; break
                    g = ((H[d, q] - p) if s > 0 else (p - L[d, q])) / R
                    for e in range(6):
                        if g >= EX[e] and hit[e] == 9999: hit[e] = q
                for e in range(7): X[k, d, j, e, v] = (EX[e] if e < 6 and hit[e] < stop else -1. if stop < 9999 else cl) - 1. / R


@njit(parallel=True, cache=True)
def run(O, H, L, C, A, U):
    n = len(O); X = np.full((NE, n, 3, 7, 2), np.nan)
    for d in prange(1, n): day(O, H, L, C, A, U, X, d)
    return X


if __name__ == "__main__":
    S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S); O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)])
    mv = np.abs(C - O[:, 930:931]); U = np.array([np.full(1380, np.nan) if i < 14 else mv[i - 14:i].mean(0) for i in range(n)]); X = run(O, H, L, C, A, U); Y = X[..., 0]; per = {"2015-20": yr <= 2020, "2021-24": yr >= 2021}; rng = np.random.default_rng(0); T = np.isfinite(Y[:, :, 0, 0])
    after = np.zeros((3, NE, n), bool); quiet = np.zeros((NE, n), bool)
    for k in range(NE):
        i = np.flatnonzero(T[k]); quiet[k, i[1:]] = np.diff(i) > 3
        for j in range(3):
            r = 0
            for d in i: after[j, k, d] = r >= 5; r = r + 1 if Y[k, d, j, 4] < 0 else 0
    def gap(v, h, l, p):
        """mean of v where h minus where l, pooled over entries, days resampled; v, h, l: (entry, day)"""
        h, l = h & p, l & p; z = np.nan_to_num(v); a = [(z * h).sum(0), h.sum(0), (z * l).sum(0), l.sum(0)]; i = rng.integers(0, n, (1500, n)); b = [x[i].sum(1) for x in a]; g = b[0] / b[1] - b[2] / b[3]; return a[0].sum() / a[1].sum() - a[2].sum() / a[3].sum(), *np.percentile(g, (2.5, 97.5))
    def verdict(u): return "REAL, +" if all(x[1] > 0 for x in u) else "REAL, -" if all(x[2] < 0 for x in u) else "NOT REAL"
    W = np.arange(NE) >= 47; say(f"{n} days, {T.sum()} entries a stop size\n\nHOW LONG DO YOU HOLD? mean R after cost by exit: 1R 2R 3R 5R 10R 20R close")
    for g, nm in ((~W, "ICT entries"), (W, "with the move")):
        for j in range(3):
            for p in per: say(f"  {nm:14} stop {ST[j]:.2f} {p} | " + " ".join(f"{np.nanmean(Y[g][:, per[p], j, e]):+.3f}" for e in range(7)))
    for nm, g in (("all entries", W | ~W), ("with the move", W)):
        say(f"\n{nm.upper()}: gap in R a trade, 2015-20 | 2021-24")
        for t, fn in (("HOLD to the close vs 2R", lambda j, p: gap(np.hstack([Y[g][:, :, j, 6], Y[g][:, :, j, 1]]), None, None, p)),):
            for j in range(3):
                u = []
                for p in per: z = (Y[g][:, :, j, 6] - Y[g][:, :, j, 1]); s, c = np.nansum(z * per[p], 0), (np.isfinite(z) & per[p]).sum(0); i = rng.integers(0, n, (1500, n)); u.append((s.sum() / c.sum(), *np.percentile(s[i].sum(1) / c[i].sum(1), (2.5, 97.5))))
                say(f"  {t:30} stop {ST[j]:.2f} | " + " | ".join("%+.3f [%+.3f, %+.3f]" % x for x in u) + f" -> {verdict(u)}")
        for t, e in (("STREAK 5 losses, then 1:10", 4),):
            for j in range(3): u = [gap(Y[g][:, :, j, e], T[g] & after[j][g], T[g] & ~after[j][g], per[p]) for p in per]; say(f"  {t:30} stop {ST[j]:.2f} | " + " | ".join("%+.3f [%+.3f, %+.3f]" % x for x in u) + f" -> {verdict(u)}")
        for j in range(3): u = [gap(Y[g][:, :, j, 4], T[g] & quiet[g], T[g] & ~quiet[g], per[p]) for p in per]; say(f"  {'WAIT 3 quiet days, then 1:10':30} stop {ST[j]:.2f} | " + " | ".join("%+.3f [%+.3f, %+.3f]" % x for x in u) + f" -> {verdict(u)}")
    FL = ("all", "after 5 losses", "after 3 quiet days", "both"); R = []; pa, pb = per["2015-20"], per["2021-24"]; co = rng.integers(0, 2, (200, NE, n))
    for k in range(NE):
        for j in range(3):
            for f, q in enumerate((T[k], T[k] & after[j, k], T[k] & quiet[k], T[k] & after[j, k] & quiet[k])):
                i = np.flatnonzero(q & pa)
                if len(i) < 150: continue
                for e in (4, 6): R.append((Y[k, i, j, e].mean(), X[k, i, j, e][np.arange(len(i)), co[:, k, i]].mean(1), k, j, f, e, q))
    R.sort(key=lambda r: -r[0]); top = np.max([r[1] for r in R], 0); say(f"\nALL THREE TOGETHER, {len(R)} versions with 150+ trades in 2015-20\n  entry | stop | filter | exit | 2015-20 trades, mean R -> 2021-24 trades, a week, win, mean R (coin 95th)"); wk = pb.sum() / 5
    for x, (m, c, k, j, f, e, q) in enumerate(R[:8]):
        i = np.flatnonzero(q & pb); v = Y[k, i, j, e]; cb = X[k, i, j, e][np.arange(len(i)), co[:, k, i]].mean(1); win = np.mean(v > (8.5 if e == 4 else 0)); say(f"  {NAMES[k]:24} {ST[j]:.2f} {FL[f]:18} {'1:10' if e == 4 else 'hold'} | {(q & pa).sum():4d} {m:+.3f} -> {len(i):4d} {len(i) / wk:.1f} {100 * win:4.1f}% {v.mean():+.3f} ({np.percentile(cb, 95):+.3f})")
        if not x: res = (m > np.percentile(top, 95), v.mean() > np.percentile(cb, 95), v.mean() > 0)
    say(f"coin's best of {len(R)}: 95th {np.percentile(top, 95):+.3f} | first line: " + " ".join(f"({t}) {'PASS' if r else 'FAIL'}" for t, r in zip("abc", res)))
    b = [(np.mean(Y[r[2], r[6] & pb, r[3], 4] > 8.5), r) for r in R if r[5] == 4 and (r[6] & pb).sum() >= 80]; b.sort(key=lambda z: -z[0]); z = b[0]; say(f"highest 1:10 win rate of any version in 2021-24 (after the fact): {100 * z[0]:.1f}% - {NAMES[z[1][2]]}, stop {ST[z[1][3]]}, {FL[z[1][4]]}; the same one in 2015-20: {100 * np.mean(Y[z[1][2], z[1][6] & pa, z[1][3], 4] > 8.5):.1f}%")
    open(os.path.join(H_, "unbearable_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
