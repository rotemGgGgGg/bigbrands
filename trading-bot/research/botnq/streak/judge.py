"""The frozen picks.json on the tick year (16 Dec 2025 - 11 Dec 2026): real fills from ticks, the same rule on bars, and 200 random-entry copies (same day, side, exits,
random minute of the same hours, on bars).      python judge.py -> judge.json"""
import os, json, numpy as np, streak_search as S, tick_engine as T; from multiprocessing import Pool; B = S.B
def leg(di, ns, px, s, t, sl, na, x):                                                     # ticks: limit exits and adds need a trade one tick beyond, the stop is a market order 50 ms later
    tt, q, t0, _ = T.day(di); i, j = np.searchsorted(tt, [ns, t0 + (B.END * 60 - 1) * 10**9], "right"); f = (np.asarray(q[i:j, 0]) - px) * s
    if not len(f): return 0.
    up, dn = np.maximum.accumulate(f), np.maximum.accumulate(-f); at = lambda M, v: int(np.searchsorted(M, v)); b = at(dn, sl); a0 = 0; k = 0
    while True:
        avg = -x * k / 2; nx = at(dn, (k + 1) * x + .25) if k < na else 10**9; lim = min(b, nx, len(f)); w = f[a0:lim] >= t + avg + .25
        if w.any(): return (k + 1) * (t - B.COMM)
        if nx < b and nx < len(f): k += 1; a0 = nx; continue
        end = (T.market(di, int(tt[i + b]) + T.LAT, s) if b < len(f) else T.market(di, int(tt[j - 1]), s)) - px; return (k + 1) * ((end * s) - avg - B.COMM)
def one(p):
    R = np.array([r for r in B.rows(B.JUD0, B.JUD1) if r in T.DAY]); st = S.SETS[p["set"]]; t, sl, na, x = S.EX[p["ex"]]; f = B.COMBO[p["f"]]; X, G, Q, Z = [], [], [], []; rng = np.random.default_rng(5)
    for i in st:
        a, b, u = S.WN[i]; sg = B.signals(a, b, u, 1, "follow", R); F = B.filters(sg, a, b, "follow"); sg = sg[F[f[0]] & F[f[1]]]; ex0 = S.EX; S.EX = [ex0[p["ex"]]]; Q.append(S.results(sg)[:, 0]); G.append(sg)
        for g in sg: h = T.enter(int(g[0]), int(g[1]), int(g[2]), g[3], "follow"); X.append(leg(int(g[0]), h[0], h[1], int(g[1]), t, sl, na, x) if h else np.nan)
        z = []
        for _ in range(200):
            v = sg.copy(); v[:, 2] = rng.integers(b, min(b + u, 930), len(v)); v[:, 3] = B.pd.DataFrame(B.N["c"][v[:, 0].astype(int)]).ffill(axis=1).values[np.arange(len(v)), v[:, 2].astype(int) + B.O - 1]; z.append(S.results(v)[:, 0])
        Z.append(np.array(z).T); S.EX = ex0
    G = np.concatenate(G); o = np.lexsort((G[:, 2], G[:, 0])); X, Q, Z = np.array(X)[o], np.concatenate(Q)[o], np.concatenate(Z)[o]; X = X[np.isfinite(X)]; rl = (Z <= 0).mean(0); r = S.summary(X)
    return dict(name=p["name"], sel=p["sel"], ticks=r, bars=S.summary(Q), rnd=dict(loss=float(rl.mean()), longest=float(np.mean([S.streaks(z > 0)[0] for z in Z.T])), mean=float(Z.mean()), beats=float((rl > (X <= 0).mean()).mean() + .5 * (rl == (X <= 0).mean()).mean()), beats_mean=float((Z.mean(0) < X.mean()).mean())))
if __name__ == "__main__":
    P = json.load(open(os.path.join(S.H, "picks.json"))); L = [(k, p) for k, v in P.items() for p in v]; base = dict(set=S.SETS.index((0, 1)), f=0)
    for e in ((4, 60, 0, 0), (4, 200, 0, 0), (4, 200, 2, 20), (8, 200, 0, 0), (8, 200, 2, 30), (10, 400, 2, 60)): p = dict(base, ex=S.EX.index(e)); p["name"] = S.name(p); p["sel"] = S.summary(S.pull(TB, (0, 1), 0, p["ex"])[1]) if (TB := globals().setdefault("TB", S.table(B.rows(B.SEL0, B.SEL1)))) else 0; L.append(("plain", p))
    with Pool(6, T.swap) as pool: O = pool.map(one, [p for _, p in L], 1)
    json.dump([dict(v=k, **o) for (k, _), o in zip(L, O)], open(os.path.join(S.H, "judge.json"), "w"), indent=1); v0 = ""
    for (k, _), r in zip(L, O):
        if k != v0: print("\n" + k); v0 = k
        s, t, b, z = r["sel"], r["ticks"], r["bars"], r["rnd"]; print(f"  before {s['losers']}/{s['n']} | TICKS {t['losers']}/{t['n']} win {t['win']:.1%} longest {t['longest']} avg {t['avg']:.0f} mean {t['mean']:+.2f} avg loss {t['avg_loss']:.0f} | bars {b['losers']} mean {b['mean']:+.2f} | random loss {z['loss']:.1%} longest {z['longest']:.0f} mean {z['mean']:+.2f}, fewer losses than {z['beats']:.0%}, better mean than {z['beats_mean']:.0%} | {r['name']}")
