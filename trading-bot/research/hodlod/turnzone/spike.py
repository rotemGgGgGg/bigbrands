"""Two ideas from Rotem's screenshots, 26 Dec 2026. A: fade the seller's fixed zones (open +- k sigma). B: fade a sharp push (z times the usual move of the last L minutes at that hour). Small stop, far target, NQ / ES, minutes.
Entry: limit (filled when traded through by a tick; a stop in the same minute counts as a loss) or turn (after the level was passed, first 1-minute close over the bar before, in at the next open).
python spike.py ev NQ ; scan NQ [SEEDS]"""
from zones import *
STP = (12, 20, 30, 40); TGT = (4, 6, 10, 15, 99); KS = (.56, .645, .745, .855, .915, 1.28, 1.35, 1.555); LB = (5, 15, 30); ZS = (2, 3, 4); COOL = 30
WINS = {"all": (5, 1290), "18-20": (5, 120), "20-03": (120, 540), "18-03": (5, 540), "03-08:30": (540, 870), "08:30-09:30": (870, 930), "09:30-11": (930, 1020), "11-15:30": (1020, 1290)}
def fam():
    return [("zone", k, 0, e) for k in KS for e in ("limit", "turn")] + [("push", L, z, e) for L in LB for z in ZS for e in ("limit", "turn")]
def outcomes(H, L, C, O, d, m, P, u, lim, mk):
    out = np.zeros((len(d), len(STP), len(TGT)), np.float32); win = np.zeros_like(out, bool); f = 4 if mk == "ES" else 1
    for a in range(0, len(d), 3000):
        q = slice(a, a + 3000); dd, mm, p = d[q], m[q], P[q][:, None]; j = np.arange(END)[None]; h, l, o = H[dd][:, :END] - p, p - L[dd][:, :END], O[dd][:, :END] - p; h = np.where(j > mm[:, None] if lim else j >= mm[:, None], h, -1e9); l = np.where(j >= mm[:, None], l, -1e9); mx = np.maximum.accumulate(h, 1); r = np.arange(len(dd)); cl = C[dd, END - 1] - P[q]
        for i, S in enumerate(STP):
            s = np.minimum(S / f, .2 * u[q]); A = l >= s[:, None]; ia = np.where(A.any(1), A.argmax(1), END); pre = np.where(ia > 0, mx[r, np.maximum(ia - 1, 0)], -1e9); ii = np.minimum(ia, END - 1); gap = np.where(ia > mm, np.minimum(-s, o[r, ii]), -s); base = np.where(ia < END, gap, cl)
            for t, k in enumerate(TGT): w = (pre >= k * s + TK) if k < 99 else np.zeros(len(s), bool); out[q, i, t] = np.where(w, k * s, base) - CO[mk]; win[q, i, t] = w if k < 99 else base > 0
    return out, win
def turn(H, L, C, d, m):                                                                  # from the pass minute on, up to 30 minutes: first close over the bar before
    out = np.full(len(d), 99999)
    for k in range(1, 31): j = np.minimum(m + k, END - 2); ok = (out == 99999) & (m + k < END - 2) & (C[d, j] > H[d, j - 1]); out[ok] = (j + 1)[ok]
    return out
def events(mk):
    W = world(mk); X = W["X"]; u = W["u"]; day = W["day"]; n = len(u); ok = np.isfinite(u) & (day >= pd.Timestamp("2012-07-01")); r2 = np.diff(X["c"], axis=1, prepend=X["o"][:, :1]) / u[:, None]; e = ok & (day < pd.Timestamp("2020-01-01")); prof = np.minimum(r2[e] ** 2, .01).mean(0); prof = np.convolve(np.r_[prof[:7][::-1], prof, prof[-7:]], np.ones(15) / 15, "valid"); cs = np.r_[0, np.cumsum(prof)]; rows = []; O1, V1 = [], []
    yd = np.r_[0, (X["c"][:-1, END - 1] - X["o"][:-1, 0]) / u[:-1]]; d5 = np.r_[np.zeros(5), (X["c"][4:-1, END - 1] - X["o"][:-5, 0])] / u
    for g in (1, -1):
        H, L, C, O = (X[k] for k in "hlco") if g == 1 else (-X["l"], -X["h"], -X["c"], -X["o"])
        for fi, (kind, a, z, en) in enumerate(fam()):
            if kind == "zone": lv = np.repeat((O[:, 0] - a * u)[:, None], M1, 1)
            else:
                lv = np.full((n, M1), -1e9); t = np.arange(1, M1); b = np.maximum(t - 1 - a, 0); sc = np.sqrt(np.maximum(cs[t] - cs[b], cs[min(a, 5)] * 0 + 1e-6)); lv[:, 1:] = C[:, b] - z * sc[None] * u[:, None]
            hit = (L <= lv - TK) & ok[:, None]; hit[:, :5] = False; hit[:, 1290:] = False
            if kind == "zone": hit &= np.cumsum(hit, 1) == 1; dd, mm = np.nonzero(hit)
            else:
                dd, mm = np.nonzero(hit); keep = np.zeros(len(dd), bool); pd_, pm = -1, -999
                for i, (x, y) in enumerate(zip(dd, mm)):
                    if x != pd_ or y - pm >= COOL: keep[i] = True; pd_, pm = x, y
                dd, mm = dd[keep], mm[keep]
            if en == "limit": P = np.minimum(lv[dd, mm], O[dd, mm])
            else: m2 = turn(H, L, C, dd, mm); q = m2 < 1290; dd, mm = dd[q], m2[q]; P = O[dd, mm]
            o, w = outcomes(H, L, C, O, dd, mm, P, u[dd], en == "limit", mk); O1.append(o); V1.append(w); rows.append(pd.DataFrame(dict(f=fi, d=dd, m=mm, g=g, k=(P - O[dd, 0]) / u[dd], yd=yd[dd] * g, d5=d5[dd] * g, u=u[dd], P=P * g)))
        print(mk, g, "done", flush=True)
    E = pd.concat(rows, ignore_index=True); E["day"] = day[E.d]; pd.to_pickle((E, np.concatenate(O1), np.concatenate(V1)), f"{TMP}/spike_{mk}.pkl"); print(len(E))
def filters(E):
    wd = E.day.dt.weekday.values; F = {}
    for w, (a, b) in WINS.items():
        x = (E.m.values >= a) & (E.m.values < b)
        for dn, y in (("any day", True), ("Sunday night / Monday", wd == 0), ("Tue-Fri", wd > 0)):
            for tn, z in (("", True), ("with 5 days", E.d5.values > 0), ("against 5 days", E.d5.values < 0), ("over .3 from open", E.k.values < -.3), ("near open", E.k.values > -.3), ("after day our way", E.yd.values > 0)): F[w, dn, tn] = x & y & z
    return F
def scan(mk, seeds):
    E, V, Y = pd.read_pickle(f"{TMP}/spike_{mk}.pkl"); k = (E.day >= pd.Timestamp("2016-01-01")).values; E, V, Y = E[k].reset_index(drop=True), V[k], Y[k]; blk = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); days = np.unique(E.d); di = np.searchsorted(days, E.d.values); nd = len(days); bd = np.zeros(nd, int); bd[di] = blk; mo = np.bincount(bd, minlength=3) / 21; F = filters(E); R = []; D = []
    rng = np.random.default_rng(0); sg = [np.ones(nd)] + [rng.choice([-1., 1.], nd) for _ in range(seeds)]
    for fi, fm in enumerate(fam()):
        mf = E.f.values == fi
        for key, m in F.items():
            i = np.flatnonzero(mf & m); c = np.bincount(blk[i], minlength=3)
            if (c < 40).any(): continue
            for a in range(len(STP)):
                for t in range(len(TGT)):
                    v = V[i, a, t]; s = np.bincount(di[i], v, minlength=nd); nn = np.bincount(di[i], minlength=nd); av = np.bincount(blk[i], v, minlength=3) / c; h = np.bincount(blk[i], Y[i, a, t], minlength=3) / c; row = [fi, key, a, t, *c / mo, *h, *av]
                    cen = s - av[bd] * nn; sd = np.sqrt(np.bincount(bd, cen ** 2, minlength=3)); row += [*(np.bincount(bd, s, minlength=3) / sd)]; Z = [np.bincount(bd, (cen - 0 * nn) * q, minlength=3) / sd for q in sg[1:]]; R.append(row); D.append(np.array(Z, np.float32))
    c = ["f", "key", "a", "t", "n0", "n1", "n2", "h0", "h1", "h2", "p0", "p1", "p2", "t0", "t1", "t2"]; R = pd.DataFrame(R, columns=c); pd.to_pickle((R, np.array(D)), f"{TMP}/spike_scan_{mk}.pkl"); show(mk)
def show(mk):
    R, D = pd.read_pickle(f"{TMP}/spike_scan_{mk}.pkl"); R["s"] = R[["t0", "t1"]].min(axis=1); FM = fam(); print(f"{mk}: {len(R)} rules | best early score {R.s.max():.2f}; sign-flipped days: " + " ".join(f"{x:.2f}" for x in np.sort(D[:, :, :2].min(2).max(0))[::-1]) + f" | rank agreement early-judge {R.s.corr(R.t2, method='spearman'):+.2f}")
    j = [R.t2.values[np.argsort(-D[:, q, :2].min(1))[:20]].mean() for q in range(D.shape[1])]; print(f"judge t of the 20 best {R.nlargest(20, 's').t2.mean():+.2f}")
    def pr(Q):
        for r in Q.itertuples(): f = FM[r.f]; print(f"  {f[0]} {f[1]} {f[2] or ''} {f[3]} | {' '.join(r.key)} | stop {STP[r.a]} 1:{TGT[r.t]} | a month {r.n0:.0f}/{r.n1:.0f}/{r.n2:.0f} | wins {r.h0:.0%}/{r.h1:.0%}/{r.h2:.0%} | pts {r.p0:+.1f}/{r.p1:+.1f}/{r.p2:+.1f} | t {r.t0:.1f}/{r.t1:.1f}/{r.t2:.1f}")
    print("best by early years, any count"); pr(R.nlargest(15, "s")); q = R[(R.n0 + R.n1 >= 20) & (R.n2 >= 15)]; print("15+ a month"); pr(q.nlargest(12, "s")); print("1:4, best early win rate, 8+ a month"); q = R[(R.t == 0) & (R[["n0", "n1", "n2"]].min(axis=1) >= 8)].copy(); q["hh"] = q[["h0", "h1"]].min(axis=1); pr(q.nlargest(10, "hh"))
    for kd in ("zone", "push"): q = R[[FM[f][0] == kd for f in R.f]]; q = q[[k == ("all", "any day", "") for k in q.key]]; print(kd, "plain, 1:4 and 1:15 with stop 20"); pr(q[(q.a == 1) & q.t.isin([0, 3])])
if __name__ == "__main__": a = sys.argv; events(a[2]) if a[1] == "ev" else scan(a[2], int(a[3]) if len(a) > 3 else 20) if a[1] == "scan" else show(a[2])
