"""Second search for extra trades: a dense grid of ranges x one or two simple filters, B's exit. Chosen ONLY on 23 Oct 2023 - 15 Dec 2025, then shown on the last year and on 2018 - Oct 2023.
How much of it is luck: the same choice made on shuffled outcomes.      python more_filter.py -> more_filter.txt, more_filter.pkl"""
import itertools, time, pickle, numpy as np, pandas as pd, more as M; from multiprocessing import Pool
W = [(a, b, u) for a in (-360, -180, 0, 60, 120, 180, 240, 300, 360, 420, 480, 510, 540, 570, 600, 630, 660) for l in (15, 30, 45, 60, 65, 90, 120, 180, 240, 360) for b in (a + l,) if 180 <= b <= 780 for u in ((min(b + 180, 930) - b),)]; W = [w for w in dict.fromkeys(W) if w != M.B]
def feats(how, T):
    z = M.Z(); di = T[:, 0].astype(int); e = T[:, 1]; f = M.scl(how)[di]; op = z["op"][di]; cl = pd.Series(z["cf"][:, M.O + 959]); a = (T[:, 3] - op) * e / f; adr = z["adr"][di]; so = (np.nanmax(z["M"]["h"][:, :M.O + 540], 1) - np.nanmin(z["M"]["l"][:, :M.O + 540], 1))[di] / adr; dow = z["dow"][di]; y = np.sign(cl - z["op"]).shift(1).values[di] * e; t20 = np.sign(cl - cl.rolling(20).mean()).shift(1).values[di] * e; g = (z["op"][di] - cl.shift(1).values[di]) * e; v = pd.Series(z["adr"] / z["op"]).rolling(250, min_periods=60).rank(pct=True).values[di]
    F = {"-": np.ones(len(T), bool), "with the day": a > 0, "50+ with the day": a > 50, "100+ with the day": a > 100, "against the day": a < 0, "night range small": so < .5, "night range big": so > .7, "yesterday with": y > 0, "yesterday against": y < 0, "20 days with": t20 > 0, "20 days against": t20 < 0, "calm": v < .4, "wild": v > .6, "long": e > 0, "short": e < 0, "before 11:00": T[:, 2] < 660, "after 11:00": T[:, 2] >= 660}
    for i, n in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")): F["not " + n] = dow != i
    return F
C = None
def combos(F): k = list(F); return [("-", "-")] + [("-", b) for b in k[1:]] + list(itertools.combinations(k[1:], 2))
def job(w):
    o = {}
    for how in ("raw", "price"): T = M.window(how, w, dirn=0, skip=()); F = feats(how, T); d = M.Z()["days"][T[:, 0].astype(int)]; o[how] = T, np.array([F[a] & F[b] for a, b in combos(F)]), d
    T, K, d = o["raw"]; A = np.asarray(d < M.MID); p = T[:, 4]; T2, K2, _ = o["price"]; r = lambda K, p: np.c_[K.sum(1), K @ (p <= 0).astype(float), K @ p]; rng = np.random.default_rng(1); sh = []
    for _ in range(20): q = p.copy(); i = np.flatnonzero(A); q[i] = rng.permutation(q[i]); sh.append(r(K[:, A], q[A]))
    return w, np.c_[r(K[:, A], p[A]), r(K[:, ~A], p[~A]), r(K2, T2[:, 4])], np.array(sh), combos(feats("raw", T))
def good(R): n, l, s = R[..., 0], R[..., 1], R[..., 2]; return (n >= 130) & (l / np.maximum(n, 1) <= .0115) & (s / np.maximum(n, 1) >= 7)
if __name__ == "__main__":
    t0 = time.time(); M.Z()
    with Pool(12) as p: Q = p.map(job, W, 1)
    names = Q[0][3]; R = np.concatenate([q[1] for q in Q]); L = [(q[0], n) for q in Q for n in names]; g = good(R); sh = np.array([good(q[2]).sum(1) for q in Q]).sum(0); print(f"{len(W)} ranges x {len(names)} filters = {len(R):,}; pass on to-Dec25 (130+ trades, losers 1.15 % or less as in B, 7+ points): {g.sum()}; on shuffled outcomes {np.median(sh):.0f} (max {sh.max()})")
    G = R[g]; tot = lambda c: f"{G[:, c].sum():.0f} trades, losers {G[:, c+1].sum()/G[:, c].sum():.2%}, mean {G[:, c+2].sum()/G[:, c].sum():+.2f}"; al = lambda c: f"losers {R[1::len(names), c+1].sum()/R[1::len(names), c].sum():.2%}, mean {R[1::len(names), c+2].sum()/R[1::len(names), c].sum():+.2f}"
    for n, c in (("chosen period", 0), ("last year", 3), ("2018-Oct23", 6)): print(f"  {n}: the passing ones together {tot(c)} | all ranges, with the day only: {al(c)}")
    nl = G[:, 4] / np.maximum(G[:, 3], 1); print(f"  of the passing: last year also losers <= 2 % and mean > 5: {np.mean((nl <= .02) & (G[:, 5] / np.maximum(G[:, 3], 1) > 5)):.0%}; old years also profitable {np.mean(G[:, 8] > 0):.0%}")
    ix = np.flatnonzero(g); sc = (R[ix, 0] + 300) / (R[ix, 1] + 300 * .03 + 1); pick, seen = [], {}
    for i in ix[np.argsort(-sc)]:
        if seen.get(L[i][0], 0) < 1: seen[L[i][0]] = 1; pick.append(i)
    print("\nbest of each range"); hm = lambda x: f"{x%1440//60:02d}:{x%60:02d}"
    for i in pick[:25]: r = R[i]; w, n = L[i]; print(f"  {hm(w[0])}-{hm(w[1])} {' + '.join(x for x in n if x != '-'):40s} chosen {r[1]:.0f}/{r[0]:.0f} {r[2]/r[0]:+.1f} | last year {r[4]:.0f}/{r[3]:.0f} {r[5]/max(r[3],1):+.1f} | old {r[7]:.0f}/{r[6]:.0f} {r[8]/max(r[6],1):+.1f}")
    pickle.dump([L[i] for i in pick], open("more_filter.pkl", "wb")); print(f"{time.time()-t0:.0f}s")
