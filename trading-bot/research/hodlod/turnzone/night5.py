"""Second long search, 26 Dec 2026: minute-level entries like Rotem's screenshots and their opposites, volume climaxes, clock marks; 64+ features; exits that cut slow trades. NQ.
Steered by three early blocks (2016 - Jun 2023), judge Jul 2023 - 2026 only written down; shuffled twin = luck (whole days' results moved inside the quarter).
python night5.py ev ; ex K ; run NAME HOURS real|shuffled|planted ; report"""
import json, glob, time; from spikeml import *
OUT5 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "night5"); ST = (12, 20, 30, 40); MG5 = [("fixed", 4), ("fixed", 6), ("fixed", 10), ("fixed", 99), ("be2", 4), ("be2", 10), ("be2", 99), ("lock3", 99), ("trail3", 99), ("t15", 4), ("t15", 10), ("t15", 99), ("t60", 4), ("t60", 10), ("t60", 99)]
def add(rows, ty, d, m, g, P): rows.append(pd.DataFrame(dict(ty=ty, d=d, m=m, g=g, P=P)))
def ev():
    W = world("NQ"); X = W["X"]; E, _, _ = pd.read_pickle(f"{TMP}/spike_NQ.pkl"); E = E[E.day >= pd.Timestamp("2016-01-01")]; FM = fam(); rows = []; O = X["o"]
    for fi, f in enumerate(FM):
        q = E[E.f == fi]; nm = f"{f[0]} {f[1]} {f[2] or ''} {f[3]}".replace("  ", " "); add(rows, "fade " + nm, q.d.values, q.m.values, q.g.values, q.P.values)
        if f[3] == "limit": m = np.minimum(q.m.values + 1, 1300); add(rows, "follow " + nm, q.d.values, m, -q.g.values, O[q.d.values, m].astype(float))
    Z = dict(np.load(os.path.expanduser("~/edge-data/databento/NQ.npz"))); t = pd.to_datetime(Z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); mn = np.asarray((t.hour * 60 + t.minute - 1080) % 1440); q = pd.DatetimeIndex(W["day"]).get_indexer((t + pd.Timedelta(hours=6)).normalize()); k = (mn < M1) & (q >= 0); v = np.zeros((len(W["u"]), M1), np.float32); v[q[k], mn[k]] = Z["v"][k]; np.save(f"{TMP}/n5vol.npy", v); base = pd.DataFrame(v).rolling(20, min_periods=10).mean().shift().rolling(1).mean().values; base = pd.DataFrame(base.T).rolling(15, min_periods=5, center=True).mean().values.T; r = v / np.maximum(base, 1); mv = X["c"] - X["o"]; ok = np.isfinite(W["u"]) & (W["day"] >= pd.Timestamp("2016-01-01"))
    for x in (3, 6):
        h = (r >= x) & (np.abs(mv) > .02 * W["u"][:, None]) & ok[:, None]; h[:, :5] = False; h[:, 1288:] = False; d, m = np.nonzero(h); s = np.sign(mv[d, m]).astype(int)
        for nm, g in (("follow", s), ("fade", -s)): add(rows, f"{nm} volume x{x}", d, m + 1, g, O[d, m + 1].astype(float))
    d, m = np.meshgrid(np.flatnonzero(ok), np.arange(30, 1290, 30), indexing="ij"); d, m = d.ravel(), m.ravel()
    for g in (1, -1): add(rows, "clock", d, m, np.full(len(d), g), O[d, m].astype(float))
    A = pd.concat(rows, ignore_index=True); ty = sorted(A.ty.unique()); A["ty"] = A.ty.map({x: i for i, x in enumerate(ty)}); A["day"] = W["day"][A.d]; A["lim"] = np.array([("limit" in x and x.startswith("fade")) for x in ty])[A.ty]; F = fx(A, W, v); names = list(F); R = np.zeros((len(names), len(A)), np.uint8); ea = np.flatnonzero((A.day < C1).values)[::7]
    for i, n in enumerate(names): x = np.nan_to_num(np.asarray(F[n], float), nan=-99); qq = np.unique(np.quantile(x[ea], np.arange(.025, 1, .025))); R[i] = np.searchsorted(qq, x, side="right")
    np.save(f"{TMP}/n5R.npy", R); pd.to_pickle((A, ty, names), f"{TMP}/n5E.pkl"); print(len(A), len(ty), len(names))
def fx(E, W, v):
    X = W["X"]; u = W["u"]; base = pd.DataFrame(v).rolling(20, min_periods=10).mean().shift().values; cv = np.c_[np.zeros(len(u)), np.cumsum(v, 1)]; cb = np.c_[np.zeros(len(u)), np.cumsum(np.nan_to_num(base), 1)]; d, m, g = E.d.values, E.m.values, E.g.values; P = E.P.values * g; U = u[d]; F = {}; l = last(m); a, b = W["pl"][d, l], W["ph"][d, l]; F["this end in"], F["other end in"] = np.where(g > 0, a, b), np.where(g > 0, b, a); F["wild"] = W["w"][d, l]; Z = world("ES"); j = pd.DatetimeIndex(Z["day"]).get_indexer(E.day); jj = np.maximum(j, 0); mv = lambda q, dd, k: (q["X"]["c"][dd, m - 1] - q["X"]["c"][dd, np.maximum(m - 1 - k, 0)]) / q["u"][dd] * g
    for k in (5, 30, 120): F[f"ES less NQ {k}m"] = np.where(j >= 0, mv(Z, jj, k) - mv(W, d, k), 0)
    for n in (1, 3, 10, 30): q = np.maximum(m - n, 0); F[f"volume {n}m"] = (cv[d, m] - cv[d, q] + 1) / (cb[d, m] - cb[d, q] + 1)
    LL = {1: levels(W, "NQ", -1)[0], -1: levels(W, "NQ", 1)[0]}
    for nm in LL[1]:
        x = np.zeros(len(E))
        for s in (1, -1): p, vf = LL[s][nm]; q = g == s; pv = p[d[q], m[q]] if p.ndim == 2 else p[d[q]]; x[q] = np.where(m[q] >= vf, (P[q] - pv) / U[q], np.nan)
        F["over " + nm] = x
    for s in (1, -1):
        H, L, C, O = fr2(X, s); q = g == s; dq, mq, pq, uq = d[q], m[q], P[q], U[q]; put = lambda n, x: F.setdefault(n, np.zeros(len(E))).__setitem__(q, x); cl = C[:, END - 1]; op = O[:, 0]
        for n in (1, 5, 15, 30, 60, 240): put(f"move {n}m", (pq - C[dq, np.maximum(mq - n, 0)]) / uq)
        lo, hi = np.minimum.accumulate(L, 1), np.maximum.accumulate(H, 1); put("over day low", (pq - lo[dq, mq - 1]) / uq); put("under day high", (hi[dq, mq - 1] - pq) / uq); put("from open", (pq - op[dq]) / uq); put("yesterday", (cl - op)[dq - 1] / u[dq - 1]); put("5 days", (cl[dq - 1] - op[np.maximum(dq - 5, 0)]) / uq); put("20 days", (cl[dq - 1] - op[np.maximum(dq - 20, 0)]) / uq); w = np.zeros(q.sum())
        for i in range(1, 11): w += H[dq, np.maximum(mq - i, 0)] - L[dq, np.maximum(mq - i, 0)]
        put("bars 10m", w / uq); put("last bar close in range", (C[dq, mq - 1] - L[dq, mq - 1]) / np.maximum(H[dq, mq - 1] - L[dq, mq - 1], TK))
    F["time"] = m; F["side"] = g; F["weekday"] = E.day.dt.weekday.values; F["sigma"] = W["sg"][d]; F["points sigma"] = U; F["round 100"] = np.mod(E.P.values * g, 100); return F
def ex(k):
    W = world("NQ"); A, ty, _ = pd.read_pickle(f"{TMP}/n5E.pkl"); X = W["X"]; n = len(A); V = np.zeros((len(MG5), n), np.float32); XT = np.zeros((len(MG5), n), np.int16); S = ST[k]
    for s in (1, -1):
        H, L, C, O = fr2(X, s); J = np.flatnonzero(A.g.values == s)
        for b in range(0, len(J), 5000):
            j = J[b:b + 5000]; d, m, lim = A.d.values[j], A.m.values[j], A.lim.values[j]; p = (A.P.values[j] * s).astype(np.float32); st = np.floor(np.minimum(S, .2 * W["u"][d]) * 4) / 4; ix = m[:, None] + np.arange(END - 30)[None]; ok = ix < END; ix = np.minimum(ix, END - 1); r = np.arange(len(j)); h, l, o, c = ((a[d[:, None], ix] - p[:, None]) / st[:, None] for a in (H, L, O, C)); h[r[lim], 0] = -9; T = ok.sum(1); mx = np.maximum.accumulate(np.where(ok, h, -9), 1); pk = np.c_[np.zeros(len(j)), np.maximum(mx[:, :-1], 0)]
            for q, (mg, tg) in enumerate(MG5):
                lv = np.full(h.shape, -1., np.float32)
                if mg == "be2": lv[pk >= 2] = 0
                if mg == "lock3": lv[pk >= 3] = 1
                if mg == "trail3": lv = np.maximum(-1, pk - 3)
                hit = (l <= lv) & ok
                if mg[0] == "t" and mg[1].isdigit(): N_ = int(mg[1:]); late = np.zeros_like(hit); late[:, N_] = o[:, N_] < .5; late &= ok; lv = np.where(late, np.minimum(o, 99), lv); hit |= late
                ia = np.where(hit.any(1), hit.argmax(1), T); w = np.zeros(len(j), bool)
                if tg < 99: up = (h >= tg + TK / st[:, None]) & ok; ib = np.where(up.any(1), up.argmax(1), 9999); w = ib < ia
                i = np.minimum(ia, T - 1); val = np.where(ia > 0, np.minimum(lv[r, i], np.where(o[r, i] < lv[r, i], o[r, i], lv[r, i])), lv[r, i]); val = np.where(ia >= T, c[r, T - 1], val); V[q, j] = np.where(w, tg, val) * st - CO["NQ"]; XT[q, j] = m + np.where(w, ib if tg < 99 else ia, ia)
    np.savez(f"{TMP}/n5x_{k}.npz", V=V, X=XT); print(k, "done", V.mean(1).round(2))
def blocks(A): D = A.day; return np.where(D < pd.Timestamp("2018-07-01"), 0, np.where(D < pd.Timestamp("2021-01-01"), 1, np.where(D < C1, 2, 3)))
def run(name, hours, mode):
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
    t0 = time.time(); rg = np.random.default_rng(sum(map(ord, name)) * 7919); A, ty, NM5 = pd.read_pickle(f"{TMP}/n5E.pkl"); R = np.load(f"{TMP}/n5R.npy", mmap_mode="r"); bl = blocks(A); days, di = np.unique(A.d.values, return_inverse=True); nd = len(days); bd = np.zeros(nd, int); bd[di] = bl; nb = np.bincount(bd); mo = nb / 21; tyv = A.ty.values; IX = [np.flatnonzero(tyv == i) for i in range(len(ty))]; mx = [int(R[i].max()) for i in range(len(R))]; qt = (A.day.dt.year * 4 + A.day.dt.quarter).values; dq = np.zeros(nd, int); dq[di] = qt; f = open(f"{OUT5}/{name}.jsonl", "a"); tried = climbs = 0; nx = tl = 0
    while time.time() - t0 < hours * 3600:
        if time.time() > nx:
            nx = time.time() + min(600, hours * 1200); k = int(rg.integers(4)); Q = np.load(f"{TMP}/n5x_{k}.npz"); VV, XX = Q["V"], Q["X"]
            if mode == "shuffled":                                                        # same type and side, near the same time, another day of the quarter
                p = np.lexsort((rg.random(len(A)), A.m.values // 30, A.g.values, tyv, qt)); g0 = np.lexsort((np.arange(len(A)), A.m.values // 30, A.g.values, tyv, qt)); mp = np.empty(len(A), int); mp[g0] = p; dur = XX - A.m.values[None]; VV = VV[:, mp]; XX = A.m.values[None] + dur[:, mp]
            if mode == "planted": z = (R[NM5.index("volume 3m")] > 30) & (R[NM5.index("5 days")] > 24); VV = VV + np.where(z, 6, 0)[None]
        grp = [int(x) for x in rg.choice(len(ty), int(rg.choice([1, 1, 2, 3])), replace=False)]; q = int(rg.integers(len(MG5))); climbs += 1
        def cond(): i = int(rg.integers(len(R))); w = rg.choice([.15, .25, .4, .6]); a = rg.random() * (1 - w); a = 0 if a < .12 else a; z = 1.01 if a + w > .88 else a + w; lo = int(a * (mx[i] + 1)); return i, lo, max(int(z * (mx[i] + 1)), lo + 1)
        cache = {}
        def base(g_): 
            key = tuple(sorted(g_)); 
            if key not in cache: cache[key] = np.concatenate([IX[i] for i in key])
            return cache[key]
        def score(g_, q_, cs):
            m = base(g_)
            for i, a, z in cs: x = R[i][m]; m = m[(x >= a) & (x < z)]
            m = m[bl[m] < 3]; n = np.bincount(bl[m], minlength=3)
            if (n < 15 * mo[:3]).any() or (n > 400 * mo[:3]).any(): return -9
            S = np.bincount(di[m], VV[q_][m], minlength=nd); return min(S[bd == b].sum() / (np.sqrt((S[bd == b] ** 2).sum()) + 1e-9) for b in range(3))
        cs = [cond() for _ in range(int(rg.integers(1, 3)))]; s = score(grp, q, cs); miss = 0
        while miss < 40:
            c2, g2, q2 = list(cs), list(grp), q; a = rg.random()
            if a < .35 and len(c2) < 4: c2.append(cond())
            elif a < .45 and len(c2) > 1: c2.pop(int(rg.integers(len(c2))))
            elif a < .6: c2[int(rg.integers(len(c2)))] = cond()
            elif a < .7: q2 = int(rg.integers(len(MG5)))
            elif a < .78: g2 = [int(x) for x in rg.choice(len(ty), int(rg.integers(1, 4)), replace=False)]
            else: i = int(rg.integers(len(c2))); f_, x, z = c2[i]; x2 = int(np.clip(x + rg.integers(-4, 5), 0, mx[f_])); c2[i] = (f_, x2, int(np.clip(z + rg.integers(-4, 5), x2 + 1, mx[f_] + 1)))
            if len({c[0] for c in c2}) < len(c2): miss += 1; continue
            s2 = score(g2, q2, c2); tried += 1
            if s2 > s: cs, grp, q, s, miss = c2, g2, q2, s2, 0
            else: miss += 1
        if s > 1.:                                                                        # real order: one position at a time, judge written down
            m = base(grp)
            for i, a, z in cs: x = R[i][m]; m = m[(x >= a) & (x < z)]
            m = m[np.lexsort((-(A.P.values * A.g.values)[m], A.m.values[m], A.d.values[m]))]; T = []; pdx, fr_ = -1, 0
            for e, dd, mm, xx in zip(m, A.d.values[m], A.m.values[m], XX[q][m]):
                if dd != pdx: pdx, fr_ = dd, 0
                if mm > fr_: T.append(e); fr_ = xx
            T = np.array(T); v = VV[q][T]; b = bl[T]; n = np.bincount(b, minlength=4)
            if (n > 5).all():
                S = np.bincount(di[T], v, minlength=nd); tt = [round(float(S[bd == i].sum() / (np.sqrt((S[bd == i] ** 2).sum()) + 1e-9)), 2) for i in range(4)]; w = [v[(b == i) & (v > 0)] for i in range(4)]; lo = [v[(b == i) & (v <= 0)] for i in range(4)]
                f.write(json.dumps(dict(mode=mode, stop=ST[k], exit=MG5[q], types=[ty[i] for i in grp], rule=[(NM5[i], a, z) for i, a, z in cs], raw=round(float(s), 2), t=tt, month=[round(float(x), 1) for x in n / mo], hit=[round(len(w[i]) / n[i], 3) for i in range(4)], rr=[round(float(w[i].mean() / -lo[i].mean()), 2) if len(w[i]) and len(lo[i]) else 0 for i in range(4)], pts=[round(float(v[b == i].mean()), 2) for i in range(4)])) + "\n")
        if time.time() - tl > 30: tl = time.time(); f.flush(); open(f"{OUT5}/{name}.status", "w").write(f"{mode} {(time.time() - t0) / 3600:.2f} hours, {climbs} climbs, {tried} rules")
    f.flush(); open(f"{OUT5}/{name}.status", "w").write(f"{mode} DONE {(time.time() - t0) / 3600:.2f} hours, {climbs} climbs, {tried} rules")
def report():
    for f in sorted(glob.glob(f"{OUT5}/*.status")): print(os.path.basename(f), open(f).read())
    L = pd.DataFrame([json.loads(x) for f in glob.glob(f"{OUT5}/*.jsonl") for x in open(f)]); T, M, H, Q, P = (np.array(L[c].tolist()) for c in ("t", "month", "hit", "rr", "pts")); L["e"] = T[:, :3].min(1); L["jt"], L["jp"], L["jh"], L["jr"], L["n"] = T[:, 3], P[:, 3], H[:, 3], Q[:, 3], M.min(1); ok = (M.min(1) >= 12) & (M.max(1) <= 120)
    for md, z in L.groupby("mode"):
        print(f"\n{md}: {len(z)} finds, {ok[z.index].sum()} with 12-120 a month"); z = z[ok[z.index]]
        for a in (.8, 1.2, 1.6, 2.): q = z[z.e >= a]; print(f"   early worst t {a}+: {len(q)} | judge t {q.jt.mean():+.2f}, positive {np.mean(q.jp > 0):.0%}, t 2+ {np.mean(q.jt >= 2):.1%}, pts {q.jp.mean():+.1f}") if len(q) else None
        eh = np.array(z.hit.tolist())[:, :3].min(1) if len(z) else []; er = np.array(z.rr.tolist())[:, :3].min(1) if len(z) else []; q = z[(eh >= .3) & (er >= 3.5)] if len(z) else z; print(f"   30%+ wins with 1:3.5+ in all early blocks: {len(q)}", f"| judge wins {q.jh.mean():.0%} 1:{q.jr.mean():.1f}" if len(q) else "")
        for r in z.nlargest(6, "e").itertuples(): print("  ", r.stop, r.exit, r.types, r.rule, "t", r.t, "mo", r.month, "hit", r.hit, "rr", r.rr, "pts", r.pts)
if __name__ == "__main__":
    a = sys.argv; os.makedirs(OUT5, exist_ok=True); {"ev": lambda: ev(), "ex": lambda: ex(int(a[2])), "run": lambda: run(a[2], float(a[3]), a[4]), "report": lambda: report()}[a[1]]()
