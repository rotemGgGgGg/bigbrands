"""Same events as spike.py, only when something else agrees: the map's odds (this end in / other end in), the other index, the state of the day. Fast scan, sign-flipped days for luck.
python spike2.py NQ part/parts ; show NQ"""
import glob; from spike import *; from scipy.sparse import csr_matrix
def load(mk):
    E, V, Y = pd.read_pickle(f"{TMP}/spike_{mk}.pkl"); k = (E.day >= pd.Timestamp("2016-01-01")).values; E, V, Y = E[k].reset_index(drop=True), V[k], Y[k]; W = world(mk); d, m, g = E.d.values, E.m.values, E.g.values; l = last(m); a, b = W["pl"][d, l], W["ph"][d, l]
    E["this"], E["oth"] = np.where(g > 0, a, b), np.where(g > 0, b, a); E["wild"] = W["w"][d, l]; O = "ES" if mk == "NQ" else "NQ"; Z = world(O); j = pd.DatetimeIndex(Z["day"]).get_indexer(E.day); jj = np.maximum(j, 0); mv = lambda q, dd, t0: (q["X"]["c"][dd, m - 1] - q["X"]["c"][dd, np.maximum(m - 1 - t0, 0)]) / q["u"][dd] * g
    E["lag"] = np.where(j >= 0, mv(Z, jj, 30) - mv(W, d, 30), 0); X = W["X"]; hi, lo = X["h"], X["l"]; E["h4"] = mv(W, d, 240); return E, V, Y
MAPF = {"": lambda E: E.g != 0, "end in 60": lambda E: E.this >= .6, "end in 75": lambda E: E.this >= .75, "end in 85": lambda E: E.this >= .85, "end in 75, other open": lambda E: (E.this >= .75) & (E.oth <= .25), "end in 85, other open": lambda E: (E.this >= .85) & (E.oth <= .25), "end in 60, other open": lambda E: (E.this >= .6) & (E.oth <= .4), "end open, other in": lambda E: (E.this <= .25) & (E.oth >= .75), "both open": lambda E: (E.this < .4) & (E.oth < .4)}
EX = {"": lambda E: E.g != 0, "5 days with": lambda E: E.d5 > 0, "4 hours with": lambda E: E.h4 > .2, "4 hours against": lambda E: E.h4 < -.2, "yesterday with": lambda E: E.yd > 0, "yesterday against": lambda E: E.yd < 0, "other index stronger": lambda E: E.lag > .05, "other index weaker": lambda E: E.lag < -.05, "calm": lambda E: E.wild < .9, "wild": lambda E: E.wild > 1.15}
W2 = ("all", "18-03", "03-08:30", "08:30-09:30", "09:30-11", "11-15:30")
def go(mk, part, parts, seeds=20):
    E, V, Y = load(mk); days = np.unique(E.d); di = np.searchsorted(days, E.d.values); nd = len(days); blk = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); bd = np.zeros(nd, int); bd[di] = blk; mo = np.bincount(bd, minlength=3) / 21; B = np.eye(3, dtype=np.float32)[bd]; rng = np.random.default_rng(0); SG = rng.choice(np.float32([-1, 1]), (seeds, nd))
    M = {k: f(E).values for k, f in MAPF.items()}; X = {k: f(E).values for k, f in EX.items()}; T = {w: ((E.m >= WINS[w][0]) & (E.m < WINS[w][1])).values for w in W2}; R, D = [], []; V, Y = V.reshape(len(V), -1), Y.reshape(len(Y), -1).astype(np.float32); FM = fam()
    for fi in range(part, len(FM), parts):
        I = np.flatnonzero(E.f.values == fi)
        for w in W2:
            for a in MAPF:
                J = I[T[w][I] & M[a][I]]
                if len(J) < 120: continue
                for x in EX:
                    i = J[X[x][J]]; c = np.bincount(blk[i], minlength=3)
                    if (c < 60).any(): continue
                    G = csr_matrix((np.ones(len(i), np.float32), (di[i], np.arange(len(i)))), (nd, len(i))); S = G @ V[i]; nn = np.bincount(di[i], minlength=nd)[:, None]; av = B.T @ S / c[:, None]; h = B.T @ (G @ Y[i]) / c[:, None]; cen = S - av[bd] * nn; sd = np.sqrt(B.T @ cen ** 2) + 1e-6; t = (B.T @ S) / sd; tz = np.stack([(B[:, :2] * q[:, None]).T @ cen / sd[:2] for q in SG]).min(1)
                    for q in range(V.shape[1]): R.append((fi, w, a, x, q // len(TGT), q % len(TGT), *c / mo, *h[:, q], *av[:, q], *t[:, q]))
                    D.append(tz.T.astype(np.float32))
    pd.to_pickle((R, np.concatenate(D)), f"{TMP}/spike2_{mk}_{part}.pkl")
def show(mk):
    P = [pd.read_pickle(f) for f in sorted(glob.glob(f"{TMP}/spike2_{mk}_*.pkl"))]; R = pd.DataFrame(sum((p[0] for p in P), []), columns=["f", "w", "map", "x", "a", "t", "n0", "n1", "n2", "h0", "h1", "h2", "p0", "p1", "p2", "t0", "t1", "t2"]); D = np.concatenate([p[1] for p in P]); FM = fam(); R["s"] = R[["t0", "t1"]].min(axis=1); luck = np.sort(D.max(0))[::-1]
    print(f"\n{mk}: {len(R)} rules | best early score {R.s.max():.2f} | luck (20 runs) " + " ".join(f"{x:.2f}" for x in luck[:6]) + f" | rank agreement {R.s.corr(R.t2, method='spearman'):+.2f} | 50 best: judge t {R.nlargest(50, 's').t2.mean():+.2f}, positive {np.mean(R.nlargest(50, 's').p2 > 0):.0%}")
    def pr(Q):
        for r in Q.itertuples(): f = FM[r.f]; print(f"  {f[0]} {f[1]} {f[2] or ''} {f[3]} | {r.w} | {r.map or '-'} | {r.x or '-'} | stop {STP[r.a]} 1:{TGT[r.t]} | a month {r.n0:.0f}/{r.n1:.0f}/{r.n2:.0f} | wins {r.h0:.0%}/{r.h1:.0%}/{r.h2:.0%} | pts {r.p0:+.1f}/{r.p1:+.1f}/{r.p2:+.1f} | t {r.t0:.1f}/{r.t1:.1f}/{r.t2:.1f}")
    print("best by early years"); pr(R.nlargest(12, "s")); n = R[["n0", "n1", "n2"]].min(axis=1); q = R[n >= 15]; print("15+ a month", len(q)); pr(q.nlargest(12, "s")); q = R[(R.t == 0) & (n >= 8)].copy(); q["hh"] = q[["h0", "h1"]].min(axis=1); print("1:4 by early win rate"); pr(q.nlargest(8, "hh"))
    g = R[(R.x == "") & (R.a == 2) & (R.t == 0)].groupby("map")[["h0", "h1", "h2", "p0", "p1", "p2"]].mean(); print(g.round(3).to_string())
if __name__ == "__main__": a = sys.argv; show(a[2]) if a[1] == "show" else go(a[1], *map(int, a[2].split("/")))
