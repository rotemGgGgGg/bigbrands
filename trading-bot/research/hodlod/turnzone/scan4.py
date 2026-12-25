"""Every pair, and every triple built on the best 250 pairs, of 370-odd conditions (each of all4.py's features in its lowest / highest 10 %, or one of its fifths): how often is 1:4 reached? Conditions and choice on 2016 - Jun 2023, judged on Jul 2023 - 2026. Then real, non-overlapping trades.
python scan4.py K [SEED]   (K = stop number 0-4; SEED: outcomes moved to other days of the quarter)"""
import sys; from all4 import *
k = int(sys.argv[1]); seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0; W = world("NQ"); d = days(W); D = W["day"][d]; per = np.where(D < C0, 0, np.where(D < C1, 1, 2)); Q = np.load(f"{TMP}/a4o.npz"); Y, V, X = Q["Y"][k], Q["V"][k], Q["X"][k]; F = np.load(f"{TMP}/a4f.npy", mmap_mode="r"); NM = pd.read_pickle(f"{TMP}/a4n.pkl"); nd = [(per == p).sum() for p in range(3)]
if seed: p = swapped(W, d, seed); Y, V, X = Y[:, :, p], V[:, :, p], X[:, :, p]
B, NB = [], []; early = np.flatnonzero(per < 2)
for f, n in enumerate(NM):
    x = np.asarray(F[f]); e = x[:, ::3][:, :, early[::3]].ravel(); uq = np.unique(e[:20000])
    if len(uq) <= 7: [(B.append(x == v), NB.append(f"{n} = {v:g}")) for v in uq]; continue
    q = np.quantile(e, [.1, .2, .4, .6, .8, .9]); cuts = [(-np.inf, q[0]), (-np.inf, q[1]), (q[1], q[2]), (q[2], q[3]), (q[3], q[4]), (q[4], np.inf), (q[5], np.inf)]; [(B.append((x > a) & (x <= b)), NB.append(f"{n} {'< %.2f' % b if a == -np.inf else '> %.2f' % a if b == np.inf else '%.2f to %.2f' % (a, b)}")) for a, b in cuts]
B = np.stack(B); m = len(B); N, H = np.zeros((3, m, m)), np.zeros((3, m, m))
for p in range(3):
    js = np.flatnonzero(per == p)
    for c in np.array_split(js, max(len(js) // 60, 1)): b = B[:, :, :, c].reshape(m, -1).astype(np.float32); y = Y[:, :, c].ravel().astype(np.float32); N[p] += b @ b.T; H[p] += (b * y) @ b.T
MIN = 30                                                                                  # marks a month at least (a trade blocks the next marks, so fewer trades than marks)
def rate(N, H): r = H / np.maximum(N, 1); ok = np.all([N[p] / nd[p] * 21 >= MIN for p in (0, 1)], 0); lo = lambda p: r[p] - np.sqrt(.16 / np.maximum(N[p] / 6, 1)); return r, np.where(ok, np.minimum(lo(0), lo(1)), -1)
r, s = rate(N, H); s = np.triu(s, 1) + np.tril(np.full_like(s, -1)); top = np.argsort(-s.ravel())[:250]; pr = [(a // m, a % m) for a in top]
N3, H3 = np.zeros((3, 250, m)), np.zeros((3, 250, m))
for p in range(3):
    js = np.flatnonzero(per == p)
    for c in np.array_split(js, max(len(js) // 60, 1)): b = B[:, :, :, c].reshape(m, -1).astype(np.float32); y = Y[:, :, c].ravel().astype(np.float32); z = np.stack([b[i] * b[j] for i, j in pr]); N3[p] += z @ b.T; H3[p] += (z * y) @ b.T
r3, s3 = rate(N3, H3); okp = s > -1; ok3 = s3 > -1; o = f"stop {ST5[k]}{' SHUFFLED ' + str(seed) if seed else ''}: {m} conditions, {okp.sum()} pairs, {ok3.sum()} triples with {MIN}+ marks a month"
for nme, R, O, Np in (("pairs", r, okp, N), ("triples", r3, ok3, N3)): e = np.minimum(R[0], R[1])[O]; j = R[2][O]; o += f"\n   {nme}: reached 1:4 in both early periods at least " + ", ".join(f"{x:.0%}: {(e >= x).sum()} (judge {j[e >= x].mean() if (e >= x).any() else 0:.0%}, over 35 % in the judge {(j[e >= x] >= .35).sum()})" for x in (.25, .28, .30, .35))
def real(M): T = lst(None, None, X, M, 0) if False else lst(None, None, X[None], M, 0); pp = per[T[:, 0]]; y, v = Y[T[:, 2], T[:, 1], T[:, 0]], V[T[:, 2], T[:, 1], T[:, 0]]; return " | ".join(f"{n} {(pp == p).sum() / nd[p] * 21:.0f}/m {y[pp == p].mean():.0%} {v[pp == p].mean():+.1f}" for p, n in ((0, "16-19"), (1, "20-23"), (2, "JUDGE")) if (pp == p).any())
seen = []; best = []
for a in np.argsort(-s3.ravel()):
    i, j = pr[a // m]; z = frozenset((i, j, a % m)); fz = {NB[q].split(" <")[0].split(" >")[0].split(" =")[0] for q in z}
    if len(z) < 3 or any(len(fz & q) >= 2 for q in seen): continue
    seen.append(fz); best.append(real(B[i] & B[j] & B[a % m])); o += "\n   " + " + ".join(NB[q] for q in z) + "\n        real trades: " + best[-1] if not seed else ""
    if len(seen) == 8: break
print(o if not seed else o + "\n        best triple, real trades: " + best[0])
