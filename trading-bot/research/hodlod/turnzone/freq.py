"""Rotem's frame, 26 Dec 2026: 15 to 120 trades a month, stop at most 40 NQ points, target at least 4 times the risk. Around the clock 18:30-15:30, both directions, any 5-minute mark while the state holds and no trade is open. NQ.
State: raw map odds this end in >= a, other end in <= b; 7 windows; 5 triggers; up to 1-8 trades a day; stops 25/30/35/40 (never over .2 sigma); stop fixed, or +1R locked after 3R, or to entry after 2R; target 1:4, 1:6, 1:10 or 16:45. 134,400 rules.
python freq.py pre K (stop number 0-3) ; run K [SEED] (K = 0-3, a quarter of the states) ; sum [SEED]"""
import sys, itertools; from manage import level; from zones import *
STP = (25, 30, 35, 40); MG = (("fixed",), ("lock", 3, 1), ("entry after", 2)); TGT = (4, 6, 10, 99); S0, S1 = 6, 258; CF = list(itertools.product(range(4), range(3), range(4))); NT = (1, 2, 3, 5, 8)
WIN = {"18:30-15:30": (6, 258), "18:30-03:00": (6, 108), "03:00-09:30": (108, 186), "09:30-11:00": (186, 204), "09:30-15:30": (186, 258), "03:00-12:00": (108, 216), "12:00-15:30": (216, 258)}; WN = list(WIN)
TR = ("none", "against us last 30 min", "with us last 30 min", "within .25 sigma of the end", "turn: 30-min low, then a 5-min close over the bar before"); PA, PB = (.4, .6, .75, .85), (.15, .25, .4, 1.01); ST = list(itertools.product(range(4), range(4), range(7), range(5)))
def days(W): return np.flatnonzero((W["day"] >= pd.Timestamp("2016-01-01")) & np.isfinite(W["u"]))
def fr(X, d, g): h, l, c, o = (X[k][d].astype(np.float32) for k in "hlco"); return (h, l, c, o) if g == 1 else (-l, -h, -c, -o)
def slot(day): y = day.year.values; return np.where(day < pd.Timestamp("2023-07-01"), y - 2016, y - 2015).astype(int)
def pre(k, delay=0):
    W = world("NQ"); d = days(W); u = W["u"][d]; s = np.minimum(STP[k], .2 * u).astype(np.float32); n = len(d); r = np.arange(n); V = np.zeros((S1 - S0, 2, 3, 4, n), np.float32); X = np.zeros((S1 - S0, 2, 3, 4, n), np.int16)
    for si, g in enumerate((1, -1)):
        H, L, C, O = (a[:, :END] for a in fr(W["X"], d, g))
        for t in range(S0, S1):
            e = t * 5 + delay; p = O[:, e]; f = (H[:, e:] - p[:, None]) / s[:, None]; a = (L[:, e:] - p[:, None]) / s[:, None]; mx = np.maximum.accumulate(f, 1); pk = np.maximum(np.c_[np.zeros(n, np.float32), mx[:, :-1]], 0); T = f.shape[1]; ib = [(mx < q + .25 / s[:, None]).sum(1) if q < 99 else np.full(n, T + 1) for q in TGT]
            for mi, mg in enumerate(MG):
                lv = level(mg, pk); hit = a <= lv; ia = np.where(hit.any(1), hit.argmax(1), T); i = np.minimum(ia, T - 1); op = (O[r, e + i] - p) / s; v = np.where(ia > 0, np.minimum(lv[r, i], op), lv[r, i]); v = np.where(ia == T, (C[:, -1] - p) / s, v)
                for ti, q in enumerate(TGT): w = ib[ti] < ia; V[t - S0, si, mi, ti] = np.where(w, q, v) * s - CO["NQ"]; X[t - S0, si, mi, ti] = (e + np.where(w, ib[ti], ia)) // 5 + 1
    np.save(f"{TMP}/fqV{delay}_{k}.npy", V); np.save(f"{TMP}/fqX{delay}_{k}.npy", X)
def parts(W, d):                                                                          # [side] -> this end's odds, triggers by slot
    P = []
    for g, a, b in ((1, "pl", "ph"), (-1, "ph", "pl")):
        H, L, C, O = fr(W["X"], d, g); n = len(d); u = W["u"][d][:, None]; c5 = C[:, 4::5]; l5 = L.reshape(n, 276, 5).min(2); h5 = H.reshape(n, 276, 5).max(2); lo = np.minimum.accumulate(l5, 1); m30 = np.minimum.accumulate(np.stack([np.c_[np.full((n, k), np.inf), l5[:, :276 - k]] for k in range(7)]), 0)
        turn = np.zeros((n, 276), bool); low = l5 <= m30[6]; turn[:, 1:] = (c5[:, 1:] > h5[:, :-1]) & (low[:, 1:] | low[:, :-1]); v = np.zeros_like(c5); v[:, 6:] = c5[:, 6:] - c5[:, :-6]
        sh = lambda z: np.c_[np.zeros((n, 1), z.dtype), z[:, :-1]][:, S0:S1]; P.append((sh(W[a][d]), sh(W[b][d]), [np.ones((n, S1 - S0), bool), sh(v < 0), sh(v > 0), sh((c5 - lo) / u <= .25), sh(turn)]))
    return P
def mask(P, st): a, b, w, t = st; x, y = WIN[WN[w]]; Z = [(p >= PA[a]) & (o <= PB[b]) & T[t] for p, o, T in P]; q = np.zeros(S1 - S0, bool); q[x - S0:y - S0] = True; M0 = Z[0] & q & (~Z[1] | (P[0][0] >= P[1][0])); return M0, Z[1] & q & ~M0
def trade(M, V, X, nmax=8):                                                               # V, X [slot, side, cfg, day] -> per trade number: day points [k, cfg, day], count, and lists if asked
    nc, n = V.shape[2:]; free = np.zeros((nc, n), np.int16); cnt = np.zeros((nc, n), np.int8); R = np.zeros((nmax, nc, n), np.float32); on = np.zeros((nmax, nc, n), bool); cc, dd = np.arange(nc)[:, None], np.arange(n)[None]
    for t in np.flatnonzero((M[0] | M[1]).any(0)):
        for s in (0, 1):
            m = M[s][:, t]
            if not m.any(): continue
            j = np.flatnonzero(m); go = (free[:, j] <= t + S0) & (cnt[:, j] < nmax); ci, ji = np.nonzero(go); di = j[ji]; k = cnt[ci, di]; R[k, ci, di] = V[t, s, ci, di]; on[k, ci, di] = True; cnt[ci, di] += 1; free[ci, di] = X[t, s, ci, di]
    return R, on
def swapped(W, d, seed): g = np.random.default_rng(seed); q = (W["day"].year * 4 + W["day"].quarter).values[d]; p = np.arange(len(d)); [p.__setitem__(np.flatnonzero(q == a), g.permutation(np.flatnonzero(q == a))) for a in np.unique(q)]; return p
def load(delay=0): V = np.concatenate([np.load(f"{TMP}/fqV{delay}_{k}.npy") for k in range(4)], 2); X = np.concatenate([np.load(f"{TMP}/fqX{delay}_{k}.npy") for k in range(4)], 2); sh = V.shape; return V.reshape(sh[0], 2, 48, sh[-1]), X.reshape(sh[0], 2, 48, sh[-1])
nm = lambda i: f"this end {PA[ST[i[0]][0]]:.0%}+, other <= {min(PB[ST[i[0]][1]], 1):.0%} | {WN[ST[i[0]][2]]} | {TR[ST[i[0]][3]]} | up to {NT[i[1]]} a day | stop {STP[CF[i[2]][0]]} {' '.join(map(str, MG[CF[i[2]][1]]))} target {'16:45' if CF[i[2]][2] == 3 else '1:' + str(TGT[CF[i[2]][2]])}"
if __name__ == "__main__":
    if sys.argv[1] == "pre": pre(int(sys.argv[2])); sys.exit()
    seed = int(sys.argv[-1]) if len(sys.argv) > (3 if sys.argv[1] == "run" else 2) else 0
    if sys.argv[1] == "run":
        K = int(sys.argv[2]); W = world("NQ"); d = days(W); P = parts(W, d); V, X = load(); u = W["u"][d]; sl = slot(W["day"][d]); od = np.arange(len(d)); G = np.eye(12, dtype=np.float32)[sl]; ids = range(K, len(ST), 4); Y = np.zeros((len(ids), 5, 48, 12, 7), np.float32)       # days, sum, squares (sigma), trades, wins, win points, loss points
        if seed: p = swapped(W, d, seed); P = [(a[p], b[p], [t[p] for t in T]) for a, b, T in P]
        for o, i in enumerate(ids):
            R, on = trade(mask(P, ST[i]), V, X); w = R > 0; cs = np.cumsum(R, 0) / u
            for ni, N in enumerate(NT): z = cs[N - 1]; Y[o, ni] = np.stack([np.broadcast_to(G.sum(0), (48, 12)), z @ G, z ** 2 @ G, on[:N].sum(0) @ G, w[:N].sum(0) @ G, (R * w)[:N].sum(0) @ G, (R * ~w)[:N].sum(0) @ G], -1)
        np.save(f"{TMP}/fq{seed}_{K}.npy", Y)
    else:
        Y = np.zeros((len(ST), 5, 48, 12, 7)); [Y.__setitem__(slice(k, None, 4), np.load(f"{TMP}/fq{seed}_{k}.npy")) for k in range(4)]
        def st(sl): z = Y[..., sl, :].sum(-2); D, a, b, n, w, wp, lp = np.moveaxis(z, -1, 0); t = a / np.sqrt(np.maximum(b - a * a / D, 1e-9)); mo = n / D * 21; rr = (wp / np.maximum(w, 1)) / np.maximum(-lp / np.maximum(n - w, 1), 1e-9); return t, mo, rr, w / np.maximum(n, 1), (wp + lp) / np.maximum(n, 1)
        def smooth(t): q = t.reshape(*t.shape[:2], 4, 3, 4); o = q.copy(); c = np.ones_like(q); o[:, :, 1:] += q[:, :, :-1]; c[:, :, 1:] += 1; o[:, :, :-1] += q[:, :, 1:]; c[:, :, :-1] += 1; return (o / c).reshape(t.shape)
        def best(sl, strict): t, mo, rr, _, _ = st(sl); ok = (mo >= 15) & (mo <= 120) & (rr >= (4 if strict else 0)); s = np.where(ok, smooth(t), -99); return np.unravel_index(s.argmax(), s.shape)
        ol, ch, ju = list(range(4)), list(range(4, 8)), list(range(8, 12)); Q = [st(x) for x in (ol, ch, ju)]
        def wf(strict):
            z = 0; pk = []; per = []
            for y in range(2019, 2027): sl = [y - 2016] if y < 2023 else [7, 8] if y == 2023 else [y - 2015]; b = best(list(range(sl[0])), strict); a = Y[b][sl].sum(0); z = z + a; pk.append(b); per.append(f"{y} {(a[5] + a[6]):+.0f}")
            return z[1] / np.sqrt(z[2] - z[1] ** 2 / z[0]), z, pk, per
        if seed: print(" | ".join(f"{Q[1][0][b]:.2f} {Q[2][0][b]:.2f} {wf(s)[0]:.2f}" for s in (0, 1) for b in [best(ch, s)])); sys.exit()
        ok = (Q[1][1] >= 15) & (Q[1][1] <= 120); print(f"{ok.size} rules, {ok.mean():.0%} trade 15-120 a month; of them positive 2016-19 {np.mean(Q[0][0][ok] > 0):.0%}, 2020-23 {np.mean(Q[1][0][ok] > 0):.0%}, judge {np.mean(Q[2][0][ok] > 0):.0%}; rank agreement choose-judge {pd.Series(Q[1][0][ok]).corr(pd.Series(Q[2][0][ok]), method='spearman'):+.2f}, 2016-19-judge {pd.Series(Q[0][0][ok]).corr(pd.Series(Q[2][0][ok]), method='spearman'):+.2f}\nmedian t 2016-19 / 2020-23 / judge")
        I = np.indices(ok.shape); SA, CA = np.array(ST), np.array(CF)
        for lab, vals, ix in (("this end", PA, SA[I[0], 0]), ("other end", PB, SA[I[0], 1]), ("window", WN, SA[I[0], 2]), ("trigger", TR, SA[I[0], 3]), ("trades a day", NT, I[1]), ("stop", STP, CA[I[2], 0]), ("management", MG, CA[I[2], 1]), ("target", TGT, CA[I[2], 2])): print(" " + lab); [print(f"   {str(v):58}" + " / ".join(f"{np.median(q[0][ok & (ix == k)]):+.1f}" for q in Q)) for k, v in enumerate(vals) if (ok & (ix == k)).any()]
        ln = lambda i: "\n".join(f"     {n:8} t {q[0][i]:+.1f}  {q[1][i]:.0f} a month, win {q[3][i]:.0%}, 1:{q[2][i]:.1f}, {q[4][i]:+.1f} pts a trade" for n, q in zip(("2016-19", "2020-23", "judge"), Q)); out = {}
        for s in (0, 1):
            t = np.where(ok & (Q[1][2] >= (4 if s else 0)), smooth(Q[1][0]), -99); print(f"\n=== {'average win at least 4 x average loss' if s else 'target 1:4 or more'}: PICK, then best of other states"); seen = set()
            for f in np.argsort(-t.ravel()):
                i = np.unravel_index(f, t.shape)
                if ST[i[0]][2:] in seen: continue
                seen.add(ST[i[0]][2:]); print("  " + nm(i)); print(ln(i))
                if len(seen) == 5: break
            tw, z, pk, per = wf(s); print(f"  chosen again every year: t {tw:+.1f}, {z[3]:.0f} trades = {z[3] / z[0] * 21:.0f} a month, win {z[4] / z[3]:.0%}, 1:{z[5] / z[4] / (-z[6] / (z[3] - z[4])):.1f}, {(z[5] + z[6]) / z[3]:+.1f} pts a trade | " + ", ".join(per)); [print(f"     {y} {nm(b)}") for y, b in zip(range(2019, 2027), pk)]
