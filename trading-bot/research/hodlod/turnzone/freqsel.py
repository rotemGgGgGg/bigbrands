"""freq.py's grid with a stricter way to choose: the rule must be good in BOTH earlier halves (score = the lower t of the two), 15-120 trades a month and average win at least 4 times the average loss in the later half, averaged with the next states, stops.
python freqsel.py [SEED]   -> pick on 2016-Jun 2023, judge; and chosen again every year 2019-2026"""
from freq import *
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0; Y = np.zeros((len(ST), 5, 48, 12, 7)); [Y.__setitem__(slice(k, None, 4), np.load(f"{TMP}/fq{seed}_{k}.npy")) for k in range(4)]
def st(sl): z = Y[..., sl, :].sum(-2); D, a, b, n, w, wp, lp = np.moveaxis(z, -1, 0); return a / np.sqrt(np.maximum(b - a * a / D, 1e-9)), n / D * 21, (wp / np.maximum(w, 1)) / np.maximum(-lp / np.maximum(n - w, 1), 1e-9), w / np.maximum(n, 1), (wp + lp) / np.maximum(n, 1)
def near(t):                                                                              # mean with next thresholds and next stops
    q = t.reshape(4, 4, 7, 5, 5, 4, 3, 4); o = q.copy(); c = np.ones_like(q)
    for ax in (0, 1, 5): a = [slice(None)] * 8; b = a.copy(); a[ax] = slice(1, None); b[ax] = slice(None, -1); a, b = tuple(a), tuple(b); o[a] += q[b]; c[a] += 1; o[b] += q[a]; c[b] += 1
    return (o / c).reshape(t.shape)
def pick(h1, h2, strict): A, B = st(h1), st(h2); ok = (B[1] >= 15) & (B[1] <= 120) & (B[2] >= (4 if strict else 0)); s = np.where(ok, np.minimum(near(A[0]), near(B[0])), -99); return s
res = []
for strict in (1, 0):
    s = pick(range(4), range(4, 8), strict); i = np.unravel_index(s.argmax(), s.shape); J = st(range(8, 12)); z = 0; per = []; pk = []
    for y in range(2019, 2027): sl = [y - 2016] if y < 2023 else [7, 8] if y == 2023 else [y - 2015]; m = (sl[0] + 1) // 2; q = pick(range(m), range(m, sl[0]), strict); b = np.unravel_index(q.argmax(), q.shape); a = Y[b][sl].sum(0); z = z + a; per.append(f"{y} {a[5] + a[6]:+.0f}"); pk.append(b)
    tw = z[1] / np.sqrt(z[2] - z[1] ** 2 / z[0]); res.append(f"{s.max():.2f} {J[0][i]:.2f} {tw:.2f}")
    if not seed:
        print(f"\n=== {'win 4 x loss for real' if strict else 'target 1:4 or more'}: best 6 (different window / trigger)"); seen = set()
        for f in np.argsort(-s.ravel()):
            i = np.unravel_index(f, s.shape)
            if ST[i[0]][2:] in seen: continue
            seen.add(ST[i[0]][2:]); print(f"  {nm(i)}\n     score {s[i]:.2f} | " + " | ".join(f"{n} t {q[0][i]:+.1f} {q[1][i]:.0f}/month win {q[3][i]:.0%} 1:{q[2][i]:.1f} {q[4][i]:+.1f} pts" for n, q in (("16-19", st(range(4))), ("20-23", st(range(4, 8))), ("JUDGE", J))))
            if len(seen) == 6: break
        print(f"  chosen again every year: t {tw:+.1f}, {z[3] / z[0] * 21:.0f} a month, win {z[4] / z[3]:.0%}, 1:{z[5] / z[4] / (-z[6] / (z[3] - z[4])):.1f}, {(z[5] + z[6]) / z[3]:+.1f} pts | " + ", ".join(per)); [print(f"     {y} {nm(b)}") for y, b in zip(range(2019, 2027), pk)]
if seed: print(" | ".join(res))
