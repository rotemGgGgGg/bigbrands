"""The night search, 26 Dec 2026: 1:4 with 35 % wins and 15-120 trades a month, NQ. Hill climbing over sets of 2-5 conditions on all4.py's 54 features, any thresholds; 5 stops (10-40) x 4 entries (at once, or a limit .5 / 1 / 2 stops better, good for 30 minutes, filled only when traded through).
Climbs on 2016 - Jun 2023 only (score = worst of three blocks). Judge (Jul 2023 - 2026) is written down but never steers. A twin runs on outcomes moved to other days: what it finds is luck.
Left for the morning, untouched: NQ 2012-2015 and ES.
python night4.py build K ; run NAME HOURS real|shuffled|planted ; report"""
import sys, time, json, os; import numpy as np, pandas as pd
TMP = os.environ["BT_TMP"]; ST5 = (10, 15, 20, 30, 40); LM = (0, .5, 1, 2); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "night"); NM = pd.read_pickle(f"{TMP}/a4n.pkl") if os.path.exists(f"{TMP}/a4n.pkl") else []
def build(k):
    from all4 import world, days, fr, END, S0, S1, NS, CO
    W = world("NQ"); d = days(W); u = W["u"][d]; n = len(d); r = np.arange(n); s = np.floor(np.minimum(ST5[k], .2 * u) * 4)[:, None] / 4; Y = np.full((4, 2, NS, n), -1, np.int8); V = np.zeros((4, 2, NS, n), np.int16); X = np.zeros((4, 2, NS, n), np.int16)
    for si, g in enumerate((1, -1)):
        H, L, C, O = (a[:, :END] for a in fr(W["X"], d, g))
        for t in range(S0, S1):
            e = t * 5; h, l, o = H[:, e:], L[:, e:], O[:, e:]; T = h.shape[1]; tt = np.arange(T)[None]
            for li, f in enumerate(LM):
                p = o[:, :1] - np.round(f * s * 4) / 4
                if f: a = l[:, :30] < p; fill = a.any(1); m = np.where(fill, a.argmax(1), 0); live, lt = tt >= m[:, None], tt > m[:, None]
                else: fill = np.ones(n, bool); m = np.zeros(n, int); live = lt = np.ones((n, T), bool)
                A = (l <= p - s) & live; B = (h >= p + 4 * s + .25) & lt; ia = np.where(A.any(1), A.argmax(1), T); ib = np.where(B.any(1), B.argmax(1), T); w = (ib < ia) & fill; i = np.minimum(ia, T - 1); gap = np.where(ia > m, np.minimum(-s[:, 0], o[r, i] - p[:, 0]), -s[:, 0]); v = np.where(w, 4 * s[:, 0], np.where(ia == T, C[:, -1] - p[:, 0], gap)) - CO["NQ"]; Y[li, si, t - S0] = np.where(fill, w, -1); V[li, si, t - S0] = np.where(fill, np.round(v * 4), 0); X[li, si, t - S0] = np.where(fill, (e + np.where(w, ib, ia)) // 5 + 1, t + 6)
    np.savez(f"{TMP}/n4_{k}.npz", Y=Y, V=V, X=X)
def ranks():
    from all4 import world, days, C1
    F = np.load(f"{TMP}/a4f.npy", mmap_mode="r"); D = world("NQ")["day"]; W = world("NQ"); d = days(W); D = W["day"][d]; early = np.flatnonzero(D < C1); R = np.zeros(F.shape, np.uint8)
    for f in range(len(F)): x = np.asarray(F[f]); q = np.unique(np.quantile(x[:, ::3][:, :, early[::3]].ravel(), np.arange(.02, 1, .02))); R[f] = np.searchsorted(q, x, side="right") if len(q) > 1 else x > q[0]
    np.save(f"{TMP}/n4r.npy", R); pd.to_pickle(D, f"{TMP}/n4d.pkl")
def run(name, hours, mode):
    S0 = 6; t0 = time.time(); g = np.random.default_rng(abs(hash(name)) % 2 ** 32 if name.isalpha() is False else sum(map(ord, name))); R = np.load(f"{TMP}/n4r.npy", mmap_mode="r"); D = pd.read_pickle(f"{TMP}/n4d.pkl"); n = len(D); blk = np.where(D < pd.Timestamp("2018-07-01"), 0, np.where(D < pd.Timestamp("2021-01-01"), 1, np.where(D < pd.Timestamp("2023-07-01"), 2, 3))); nb = np.bincount(blk); ne = int(nb[:3].sum()); assert (blk[:ne] < 3).all()
    qt = (D.year * 4 + D.quarter).values; mx = R.max((1, 2, 3)).astype(int); RE = np.ascontiguousarray(R[:, :, :, :ne]).reshape(len(R), -1); dayix = np.tile(np.arange(ne), 2 * R.shape[2]); bl = blk[dayix]; log = open(f"{OUT}/{name}.jsonl", "a", encoding="utf-8"); tried = starts = 0; k = -1; tl = 0; next_ = 0
    while time.time() - t0 < hours * 3600:
        if time.time() > next_:                                                           # new stop every 10 minutes, new shuffle too
            next_ = time.time() + (600 if hours > .5 else hours * 3600 / 3); k = (k + 1) % 5 if k >= 0 else int(g.integers(5)); Q = np.load(f"{TMP}/n4_{k}.npz"); Y, V, X = Q["Y"], Q["V"], Q["X"]
            if mode == "shuffled": p = np.arange(n); [p.__setitem__(np.flatnonzero(qt == a), g.permutation(np.flatnonzero(qt == a))) for a in np.unique(qt)]; Y, V, X = Y[..., p], V[..., p], X[..., p]
            if mode == "planted": a, b, c = NM.index("move 60m"), NM.index("volume 30m"), NM.index("above day low"); hit = (R[a] < 12) & (R[b] > 36) & (R[c] < 14); Y = np.where(hit[None] & (Y >= 0), g.random(Y.shape) < .37, Y).astype(np.int8)
            YE = [Y[i][:, :, :ne].reshape(-1) for i in range(4)]
        li = int(g.integers(4)); y = YE[li]; starts += 1
        def cond(): f = int(g.integers(len(R))); w = g.choice([.1, .2, .3, .5]); a = g.random() * (1 - w); a = 0 if a < .12 else a; b = 1.01 if a + w > .9 else a + w; return f, int(a * (mx[f] + 1)), max(int(b * (mx[f] + 1)), int(a * (mx[f] + 1)) + 1)
        def sel(cs):
            m = None
            for f, a, b in cs:
                if m is None: m = np.flatnonzero((RE[f] >= a) & (RE[f] < b))
                else: z = RE[f][m]; m = m[(z >= a) & (z < b)]
            return m[y[m] >= 0]
        def score(cs):
            m = sel(cs)
            if len(m) < 30 * ne / 21: return -1
            b = bl[m]; c = np.bincount(b, minlength=3); 
            if (c < 25 * nb[:3] / 21).any(): return -1
            dd = [len(np.unique(dayix[m[b == i]])) for i in range(3)]
            if min(dd[i] / nb[i] for i in range(3)) < .3: return -1
            h = np.bincount(b, y[m], minlength=3) / c; return min(h[i] - .4 / (dd[i] * 1.5) ** .5 for i in range(3))
        cs = [cond() for _ in range(int(g.integers(1, 3)))]; s = score(cs); miss = 0
        while miss < 45:
            c2 = list(cs); a = g.random()
            if a < .45 and len(c2) < 5: c2.append(cond())
            elif a < .6 and len(c2) > 1: c2.pop(int(g.integers(len(c2))))
            elif a < .75: c2[int(g.integers(len(c2)))] = cond()
            else: i = int(g.integers(len(c2))); f, x, z = c2[i]; x2 = int(np.clip(x + g.integers(-4, 5), 0, mx[f])); c2[i] = (f, x2, int(np.clip(z + g.integers(-4, 5), x2 + 1, mx[f] + 1)))
            if len({q[0] for q in c2}) < len(c2): miss += 1; continue
            s2 = score(c2); tried += 1
            if s2 > s: cs, s, miss = c2, s2, 0
            else: miss += 1
        if s > .20:                                                                       # real, non-overlapping trades in every block, judge included
            M = np.ones(R.shape[1:], bool)
            for f, a, b in cs: M &= (R[f] >= a) & (R[f] < b)
            free = np.zeros(n, int); T = []
            for t in np.flatnonzero(M.any((0, 2))):
                for si in (0, 1): j = np.flatnonzero(M[si, t] & (free <= t + S0)); T.append(np.c_[j, np.full(len(j), t), np.full(len(j), si)]); free[j] = X[li, si, t, j]
            T = np.concatenate(T); yy = Y[li, T[:, 2], T[:, 1], T[:, 0]]; vv = V[li, T[:, 2], T[:, 1], T[:, 0]] / 4; ok = yy >= 0; b = blk[T[:, 0]][ok]; c = np.bincount(b, minlength=4)
            if (c > 0).all(): log.write(json.dumps(dict(mode=mode, stop=ST5[k], limit=LM[li], rule=[(NM[f], a, b_) for f, a, b_ in cs], score=round(float(s), 4), month=[round(x, 1) for x in (c / nb * 21).tolist()], hit=[round(x, 4) for x in (np.bincount(b, yy[ok], minlength=4) / c).tolist()], pts=[round(x, 2) for x in (np.bincount(b, vv[ok], minlength=4) / c).tolist()])) + "\n")
        if time.time() - tl > 60: tl = time.time(); log.flush(); open(f"{OUT}/{name}.status", "w").write(f"{mode} {(time.time() - t0) / 3600:.2f} hours, {starts} climbs, {tried} rules tried")
    log.flush(); open(f"{OUT}/{name}.status", "w").write(f"{mode} DONE {(time.time() - t0) / 3600:.2f} hours, {starts} climbs, {tried} rules tried")
def report():
    import glob
    for f in sorted(glob.glob(f"{OUT}/*.status")): print(os.path.basename(f), open(f).read())
    L = pd.DataFrame([json.loads(x) for f in glob.glob(f"{OUT}/*.jsonl") for x in open(f, encoding="utf-8")]); H = np.array(L.hit.tolist()); M = np.array(L.month.tolist()); P = np.array(L.pts.tolist()); L["early"] = H[:, :3].min(1); L["judge"] = H[:, 3]; L["jp"] = P[:, 3]; ok = (M[:, :3].mean(1) >= 15) & (M.max(1) <= 120)
    for md, z in L[ok].groupby("mode"): print(f"\n{md}: {len(z)} finds with 15-120 a month | " + " | ".join(f"early worst block {a:.0%}+: {len(q)}, judge mean {q.judge.mean() if len(q) else 0:.1%}, judge 30%+ {np.mean(q.judge >= .3) if len(q) else 0:.1%}, 35%+ {(q.judge >= .35).sum()}, {q.jp.mean() if len(q) else 0:+.1f} pts" for a in (.2, .24, .26, .28, .3, .35) for q in [z[z.early >= a]]))
    for md, z in L[ok].groupby("mode"):
        print(f"\nbest 5 by early years only, {md}")
        for _, q in z.sort_values("score", ascending=False).head(5).iterrows(): print("  ", q.stop, "limit", q["limit"], q.rule, "hit", q.hit, "a month", q.month, "pts", q.pts)
if __name__ == "__main__": a = sys.argv; build(int(a[2])) if a[1] == "build" else ranks() if a[1] == "ranks" else run(a[2], float(a[3]), a[4]) if a[1] == "run" else report()
