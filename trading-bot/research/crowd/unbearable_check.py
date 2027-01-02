"""Round S5 follow-up, tries to break the one thing that lived: with the move + hold.  python crowd/unbearable_check.py <nq.pkl>"""
import sys, os, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import unbearable as Q; F = Q.F; OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S); O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)]); mv = np.abs(C - O[:, 930:931]); rng = np.random.default_rng(0)
def trades(x, st, late=0, bp=1., flip=False, ex=1e9):
    r = []
    for d in range(14, n):
        u = mv[d - 14:d].mean(0)
        for q in range(944, 1260, 5):
            z = C[d, q] - O[d, 930]
            if abs(z) > u[q] * x:
                s = (1 if z > 0 else -1) * (-1 if flip else 1); m = q + late; p = C[d, m]; R = st * A[d]; h, l = (H[d, m + 1:1316] - p, L[d, m + 1:1316] - p) if s > 0 else (p - L[d, m + 1:1316], p - H[d, m + 1:1316]); k = np.flatnonzero(l <= -R); j = np.flatnonzero(h >= 10 * R); k = k[0] if len(k) else 9999; j = j[0] if len(j) else 9999
                r.append((d, s, (-1 if k < 9999 else (C[d, 1315] - p) * s / R) - bp / R, (10 if j < k else -1 if k < 9999 else (C[d, 1315] - p) * s / R) - bp / R, j < k, R)); break
    return np.array(r)
def ci(v): i = rng.integers(0, len(v), (4000, len(v))); return "%+.2f [%+.2f, %+.2f]" % (v.mean(), *np.percentile(v[i].mean(1), (2.5, 97.5)))
def streak(v):
    b = c = 0
    for x in v: c = c + 1 if x < 0 else 0; b = max(b, c)
    return b
for st in (.05, .1):
    for x in (1., 1.5, 2.):
        say(f"\nleaves usual move x{x}, stop {st} A")
        for nm, a, b in (("2015-20", 2015, 2020), ("2021-24", 2021, 2024)):
            g = lambda t: t[(yr[t[:, 0].astype(int)] >= a) & (yr[t[:, 0].astype(int)] <= b)]
            t = g(trades(x, st)); v = t[:, 2]; w = v > 0
            say(f"  {nm}: {len(t)} trades, {len(t) / (b - a + 1) / 52:.1f} a week, stop {np.median(t[:, 5]):.0f} bp | HOLD {ci(v)} R, wins {100 * w.mean():.0f}% of {v[w].mean():.1f} R, longest losing run {streak(v)}, without the 10 best {np.sort(v)[:-10].mean():+.2f} | reaches 1:10 {100 * t[:, 4].mean():.1f}%, exit there {t[:, 3].mean():+.2f} | long {v[t[:, 1] > 0].mean():+.2f} short {v[t[:, 1] < 0].mean():+.2f}")
            say(f"           2 bp {g(trades(x, st, bp=2.))[:, 2].mean():+.2f} | 3 bp {g(trades(x, st, bp=3.))[:, 2].mean():+.2f} | a minute late {g(trades(x, st, late=1))[:, 2].mean():+.2f} | other side {g(trades(x, st, flip=True))[:, 2].mean():+.2f}")
        t = trades(x, st); say("           by year: " + " ".join(f"{y} {t[yr[t[:, 0].astype(int)] == y, 2].mean():+.2f}" for y in range(2015, 2025)))
open(os.path.join(H_, "unbearable_check_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
