"""Round S6 - S as fuel (rules in RESULTS.md).  python crowd/fuel.py <nq.pkl>"""
import sys, os, math, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import stm_engine as E; F = E.F; OUT = []; NM = ("TRAPPED", "STUBBORN", "BURNED", "FUEL", "LEAN")
def say(x=""): print(x, flush=True); OUT.append(x)
S = [s for s in F.sessions(sys.argv[1]) if s["d"].year <= 2024]; yr = np.array([s["d"].year for s in S]); n = len(S); O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)]); mv = np.abs(C - O[:, 930:931])
def trades(x):
    r = []
    for d in range(14, n):
        u = mv[d - 14:d].mean(0)
        for q in range(944, 1260, 5):
            z = C[d, q] - O[d, 930]
            if abs(z) > u[q] * x:
                s = 1 if z > 0 else -1; p = C[d, q]; R = .1 * A[d]; h, l = (H[d, q + 1:1316] - p, L[d, q + 1:1316] - p) if s > 0 else (p - L[d, q + 1:1316], p - H[d, q + 1:1316]); k = np.flatnonzero(l <= -R); j = np.flatnonzero(h >= 10 * R); k = k[0] if len(k) else 9999; j = j[0] if len(j) else 9999
                r.append((d, q, s, (-1 if k < 9999 else (C[d, 1315] - p) * s / R) - 1 / R, j < k, q, q * q / 1e3, abs(z) / A[d], abs(z) / u[q], (H[d, :q + 1].max() - L[d, :q + 1].min()) / A[d], (H[d, 930:q + 1].max() - L[d, 930:q + 1].min()) / A[d], (p - C[d, q - 15]) * s / A[d], (p - C[d, q - 60]) * s / A[d])); break
    return np.array(r)
def five(X, t):
    d, q = t[:, 0].astype(int), t[:, 1].astype(int); z = np.where(t[:, 2] > 0, 1, 0); g = X[d, q].astype(float); i = np.arange(len(t)); a, w = g[i, z], g[i, 1 - z]; b = np.array([X[x, y - 59:y + 1, k].sum(0) for x, y, k in zip(d, q, z)], float)
    return np.c_[a[:, 2], b[:, 1], b[:, 6], a[:, 5], a[:, 0] / (a[:, 0] + w[:, 0] + 1)]
def rk(v): u, i, c = np.unique(v, return_inverse=True, return_counts=True); return (np.cumsum(c) - (c - 1) / 2)[i]      # ties share a rank
def thirds(v, a):
    """0 few, 1 middle, 2 many; lines from 2015-20; when more than a third have none: none / below / above the median of the rest"""
    q = np.quantile(v[a], (1 / 3, 2 / 3)); return np.digitize(v, q) if q[0] > v[a].min() else np.where(v <= v[a].min(), 0, np.where(v <= np.median(v[a & (v > v[a].min())]), 1, 2))
def zs(x, t, j):
    Z = t[j, 5:]; Z = np.c_[np.ones(j.sum()), (Z - Z.mean(0)) / Z.std(0)]; c = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]; r = rk(x[j]) / j.sum(); e = c(r) * c(t[j, 3]); return e.sum() / math.sqrt((e ** 2).sum())
p1 = lambda z: .5 * math.erfc(z / math.sqrt(2)); X1, _ = E.engine(O, H, L, C, A, False)
if len(sys.argv) > 2:                                             # round S7: python crowd/fuel.py <file.pkl> <name>
    t = trades(1.); a = np.ones(len(t), bool); I = five(X1, t)[:, 1]; k = thirds(I, a); z = -zs(I, t, a); m = [t[k == v, 3].mean() for v in range(3)]; ok = p1(z) < .05 and m[0] > m[2]
    print(f"{sys.argv[2]}: {S[0]['d'].date()} .. {S[-1]['d'].date()}, {len(t)} trades, all {t[:, 3].mean():+.2f} R | few S {m[0]:+.2f} middle {m[1]:+.2f} many {m[2]:+.2f} | z {z:+.2f} p {p1(z):.3f} -> {'PASS' if ok else 'FAIL'}"); sys.exit()
X2, _ = E.engine(O, H, L, C, A, True)
for x in (1., 1.5, 2.):
    t = trades(x); y = yr[t[:, 0].astype(int)]; a, b = y <= 2020, y >= 2021; I, R = five(X1, t), five(X2, t); za = [zs(I[:, i], t, a) for i in range(5)]; zb = [zs(I[:, i], t, b) for i in range(5)]
    say(f"\nleaves the usual move x{x}: {a.sum()} + {b.sum()} trades, {t[a, 3].mean():+.2f} and {t[b, 3].mean():+.2f} R\n             z ICT 2015-20 2021-24 | z random traders | mean R and 1:10% by thirds (few S -> many S), 2015-20 | 2021-24")
    for i, nm in enumerate(NM):
        k = thirds(I[:, i], a); say(f"  {nm:9} {za[i]:+12.2f} {zb[i]:+7.2f} | {zs(R[:, i], t, a):+6.2f} {zs(R[:, i], t, b):+6.2f} | " + " | ".join("  ".join(f"{t[j & (k == v), 3].mean():+.2f} ({100 * t[j & (k == v), 4].mean():.1f}%)" for v in range(3)) for j in (a, b)))
    i = int(np.argmax(np.abs(za))); sg = np.sign(za[i]); k = thirds(I[:, i], a); g = [(t[j & (k == 2), 3].mean() - t[j & (k == 0), 3].mean()) * sg for j in (a, b)]; zj = sg * zb[i]
    say(f"  {'JUDGE' if x == 1 else 'reported'}: {NM[i]}, {'MORE' if sg > 0 else 'LESS'} S = longer run | (a) z {zj:+.2f} p {p1(zj):.3f} {'PASS' if p1(zj) < .05 else 'FAIL'} | (b) random {sg * zs(R[:, i], t, b):+.2f} {'PASS' if zj > sg * zs(R[:, i], t, b) else 'FAIL'} | (c) top minus bottom third {g[0]:+.2f} / {g[1]:+.2f} R {'PASS' if min(g) > 0 else 'FAIL'}")
open(os.path.join(H_, "fuel_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
