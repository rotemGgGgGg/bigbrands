"""Opens Jul 2023 - Dec 2026 once: the picks, random entries, walk-forward of the whole choice, the choice on shuffled days; then why the 80 break was weak before 2020.   python judge.py -> judge.txt"""
from ideas import *; from multiprocessing import Pool
def one(m):
    W, V = build(m); day = W["day"]; u = W["u"]; pick = pd.read_pickle(f"{TMP}/mapedge_pick_{m}.pkl"); combos = sorted({(v["st"], v["tg"]) for v in V}); ok, T = table(W, combos); ci = {c: i for i, c in enumerate(combos)}; pos = np.full(len(day), -1); pos[ok] = np.arange(len(ok)); r = np.random.default_rng(11); c = CO[m]; L = []
    E = np.stack([np.repeat(ok[::9], 3), np.tile([400, 935, 1200], len(ok[::9])), np.where(np.arange(3 * len(ok[::9])) % 2, 1, -1)], 1); px = W["X"]["o"][E[:, 0], E[:, 1]]; g = pay(paths(W, np.c_[E, px, np.ones(len(E))].astype(float)), .25, 4)[0]; L.append(f"=== {m}\ncheck, table against trade engine: largest gap {np.abs(g - T[ci[.25, 4], np.where(E[:, 2] > 0, 0, 1), pos[E[:, 0]], E[:, 1] // 5]).max():.4f} u")
    qtr = (day.year * 4 + day.quarter).values[ok]; grp = [np.flatnonzero(qtr == q) for q in np.unique(qtr)]; same = {i: g_ for g_ in grp for i in g_}; ut = u[ok]
    def rnd(v, k, n=1000):
        d, s, mi = pos[v["d"][k]], np.where(v["sn"][k] > 0, 0, 1), np.minimum(v["m"][k] // 5, 271); D = np.stack([r.choice(same[i], n) for i in d], 1); x = T[ci[v["st"], v["tg"]], s[None], D, mi[None]]; return ((x * ut[D] - c)).mean(1), (x - c / ut[D]).mean(1)
    def line(v, k): x = v["x"][k]; p = x * u[v["d"][k]]; w = p > 0; return f"n {len(p)} win {w.mean():.0%} avg {p.mean():+.1f} pts ${p.mean() * USD[m]:+.1f} avg win {p[w].mean():.0f} avg loss {p[~w].mean():.0f} (1:{-p[w].mean() / p[~w].mean():.1f}) t {tstat(x):+.1f}"
    L.append("PICKS")
    for i, j in enumerate(pick): v = V[j]; a = day[v["d"]] < C1; b = ~a; R, Ru = rnd(v, b); p = v["x"][b] * u[v["d"][b]]; L.append(f" idea {i+1}: {nm(v)}\n   choose {line(v, a)}\n   JUDGE  {line(v, b)} | random avg {R.mean():+.1f} pts, beats {np.mean(p.mean() > R):.1%} (in u {np.mean(v['x'][b].mean() > Ru):.1%}) | by year " + ", ".join(f"{y} {q.mean():+.0f} ({len(q)})" for y, q in pd.Series(p).groupby(day[v['d'][b]].year)))
    cut = pd.date_range("2021-07-01", "2027-01-01", freq="6MS"); half = np.searchsorted(cut, day, side="right")                                    # 0 = before Jul 2021
    def wf(X, idx):                                                                       # X: list of (half, x in u, points); picks before each half year
        tot = []; name = []; nb = len(cut); M = np.array([[(h == b).sum() for b in range(nb)] for h, _, _ in X]); s1 = np.array([np.bincount(h, x, nb) for h, x, _ in X]); s2 = np.array([np.bincount(h, x * x, nb) for h, x, _ in X])
        for b in range(1, nb):
            n = M[:, :b].sum(1); a = s1[:, :b].sum(1) / np.maximum(n, 1); sd = np.sqrt(np.maximum(s2[:, :b].sum(1) / np.maximum(n, 1) - a * a, 1e-12)); t = np.where(n >= 40, a / sd * np.sqrt(n), -99); j = int(t.argmax()); h, x, p = X[j]; tot.append(np.c_[x[h == b], p[h == b]]); name.append(j)
        return np.concatenate(tot), name
    H = [half[v["d"]] for v in V]; real = [(h, v["x"], v["x"] * u[v["d"]]) for h, v in zip(H, V)]; G = {k: [j for j, v in enumerate(V) if k == 0 or v["idea"] == k] for k in (1, 2, 3, 0)}; res = {k: wf([real[j] for j in g_], g_) for k, g_ in G.items()}; pl = {k: [] for k in G}
    idx = [(ci[v["st"], v["tg"]], np.where(v["sn"] > 0, 0, 1), pos[v["d"]], np.minimum(v["m"] // 5, 271)) for v in V]
    for _ in range(500):
        sh = np.arange(len(ok)); [sh.__setitem__(g_, r.permutation(g_)) for g_ in grp]; X = [];
        for (a, s, d, mi), h in zip(idx, H): D = sh[d]; x = T[a, s, D, mi]; X.append((h, x - c / ut[D], x * ut[D] - c))
        for k, g_ in G.items(): pl[k].append(wf([X[j] for j in g_], g_)[0].mean(0))
    L.append("WALK-FORWARD, the whole choice again every half year, Jul 2021 - Dec 2026")
    for k in G: q, nn = res[k]; P = np.array(pl[k]); p = q[:, 1]; L.append(f" {'idea ' + str(k) if k else 'all ideas'}: n {len(p)} win {np.mean(p > 0):.0%} avg {p.mean():+.1f} pts ${p.mean() * USD[m]:+.1f} avg win {p[p>0].mean():.0f} loss {p[p<=0].mean():.0f} t {tstat(q[:, 0]):+.1f} | choice on random entries: avg {P[:, 1].mean():+.1f}, real beats {np.mean(q[:, 0].mean() > P[:, 0]):.1%} (points {np.mean(p.mean() > P[:, 1]):.1%}) | last pick {nm(V[G[k][nn[-1]]])}, different picks {len(set(nn))}")
    L.append("ALL VERSIONS in the judge period: " + ", ".join(f"idea {i}: {np.mean([v['x'][day[v['d']] >= C1].mean() > 0 for v in V if v['idea'] == i]):.0%} make money, rank agreement with choosing {pd.Series([v['x'][day[v['d']] < C1].mean() for v in V if v['idea'] == i]).corr(pd.Series([v['x'][day[v['d']] >= C1].mean() for v in V if v['idea'] == i]), method='spearman'):+.2f}" for i in (1, 2, 3)))
    L.append("IDEA 1 BY HOUR AND FILTER, 80 line touch, stop .25 target 4R (choose | judge)")
    for v in V:
        if v["idea"] == 1 and "touch" in v["name"] and v["st"] == .25 and v["tg"] == 4: a = day[v["d"]] < C1; f = lambda k: f"n {k.sum():3d} {(v['x'][k] * u[v['d'][k]]).mean():+6.1f} pts t {tstat(v['x'][k]):+.1f}" if k.sum() > 5 else f"n {k.sum()}"; L.append(f"   {v['name']:45} {f(a)} | {f(~a)}")
    return "\n".join(L), {nm(v): (v["x"][day[v["d"]] >= C1] * u[v["d"]][day[v["d"]] >= C1]).mean() for v in V}, [nm(V[j]) for j in pick]
def why(m):
    W = world(m); day = W["day"]; u = W["u"]; vol = W["sg"]; E = e_break(W, 80, "touch", 1, 1290, pd.Timestamp("2011-01-01")); d = E[:, 0].astype(int); P = paths(W, E); L = [f"=== {m}: 80 line touch, with the move. gross = before costs, in % of the day's sigma"]; g = pay(P, .25, 4)[0]; cst = CO[m] / u[d]; old = day[d] < C0; wl = W["w"][d, last(E[:, 1].astype(int))]
    for n, k in [("before 2020", old), ("2020 on", ~old)] + [(f"{a}-{a + 2}", (day[d].year >= a) & (day[d].year <= a + 2)) for a in (2012, 2015, 2018, 2021, 2024)]: L.append(f"   {n:12} n {k.sum():4d} gross {g[k].mean() * 100:+.1f} t {tstat(g[k]):+.1f}, cost {cst[k].mean() * 100:.1f}, net {(g - cst)[k].mean() * 100:+.1f} t {tstat((g - cst)[k]):+.1f}, sigma {np.median(vol[d][k]):.2%} = {np.median(u[d][k]):.0f} pts")
    for nn, z in (("sigma of the day", vol[d]), ("sigma against its last year", vol[d] / pd.Series(vol).rolling(250, min_periods=60).median().values[d]), ("wildness at the break", wl)):
        q = np.nanquantile(z, [1 / 3, 2 / 3]); b = np.digitize(z, q)
        for per, k in (("before 2020", old), ("2020 on", ~old)): L.append(f"   by {nn}, {per}: " + ", ".join(f"{t} n {(k & (b == i)).sum()} gross {g[k & (b == i)].mean() * 100:+.1f} (t {tstat(g[k & (b == i)]):+.1f})" for i, t in enumerate(("low", "mid", "high"))))
    return "\n".join(L)
if __name__ == "__main__":
    with Pool(4) as p: a = p.map_async(one, ["NQ", "ES"], 1); b = p.map_async(why, ["NQ", "ES"], 1); A, B = a.get(), b.get()
    print("\n".join(x[0] for x in A)); print("SAME PICK ON THE OTHER MARKET, judge period"); [print(f"   {x} pick {q}: other market {A[1 - i][1][q]:+.1f} pts") for i, x in enumerate(("NQ", "ES")) for q in A[i][2]]; print("\n".join(B))
