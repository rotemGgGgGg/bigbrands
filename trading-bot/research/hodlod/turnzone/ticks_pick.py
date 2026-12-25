"""Bottom / top ticks in the map's direction, up to 1, 2 or 3 tries a day (the next only after the stop of the one before). Stop under the tick, NQ at most 40 points, target 4R, 6R, 10R or 16:45.
Grid of 1,296, chosen on NQ 2020 - Jun 2023 among those with ES above zero there (n 150+), judged after; chosen again every year.   python ticks_pick.py main | placebo SEED (results swapped between days: same market, side, 10 minutes, risk size, quarter)"""
import sys, itertools; from zones import *; A_ = sys.argv[1:]
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
E = pd.concat([pd.read_pickle(f"{TMP}/ticks_{m}.pkl") for m in ("NQ", "ES")], ignore_index=True).sort_values(["m", "d", "e"], kind="stable").reset_index(drop=True); E = E[(E.e >= 930) & (E.e < 1200) & (E.risk >= .05) & (E.pin >= .4)].reset_index(drop=True); per = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); yr = E.day.dt.year.values; nq = (E.m == "NQ").values; day = (E.m.map({"NQ": 0, "ES": 1}) * 100000 + E.d).values; e = E.e.values; xs = E["xs"].values
GR = list(itertools.product((.4, .5, .6, .75), (.25, .4, 1), (990, 1080, 1200), (.05, .1), (15, 60), (1, 2, 3), (4, 6, 10, 99))); PI, PO, LK, RK = E.pin.values, E.pout.values, E.look.values, E.risk.values
def tries(ix, k, x):                                                                      # rows in time order -> kept rows
    if k == 1: return ix[np.r_[True, day[ix][1:] != day[ix][:-1]]] if len(ix) else ix
    out = []; cd = -1; c = 0; free = 0
    for i in ix:
        if day[i] != cd: cd = day[i]; c = 0; free = 0
        if c < k and e[i] >= free: out.append(i); c += 1; free = xs[i] + 1 if x[i] < 0 else 99999
    return np.array(out, int)
def choose(RT, C):
    T = {}
    for r in GR:
        a, b, h, rk, lk, k, t = r; ix = np.flatnonzero((PI >= a) & (PO <= b) & (e < h) & (RK >= rk) & (LK >= lk)); T[r] = tries(ix, k, RT[t])
    N = {t: RT[t] - C for t in RT}; S = []
    for r, i in T.items():
        x = N[r[-1]][i]; f = lambda j, q: x[(per[i] == j) & (nq[i] == q)]
        if len(f(1, True)) >= 150: S.append((tt(f(1, True)), tt(f(1, False)), tt(f(2, True)), tt(f(2, False)), tt(f(0, True)), r))
    ok = sorted([s for s in S if s[1] > 0], key=lambda s: -s[0]); o = []; pk = []
    for y in range(2019, 2027):
        b = max(((tt(x), n, r) for n, (r, i) in enumerate(T.items()) for x in [N[r[-1]][i[(yr[i] < y) & (yr[i] >= y - 5) & nq[i]]]] if len(x) >= 150), default=None)
        if b: r = b[2]; pk.append(r); i = T[r][(yr[T[r]] == y) & nq[T[r]]]; o.append(np.c_[i, N[r[-1]][i]])
    return T, N, S, ok, np.concatenate(o), pk
RT = {t: E[f"r{t}"].values for t in (4, 6, 10, 99)}; C = E.c.values; R = E.R.values
nm = lambda r: f"this end {r[0]:.0%}+, other end at most {r[1]:.0%}, 09:30-{int(r[2] // 60 + 18) % 24}:{r[2] % 60:02d}, risk {r[3]}+ sigma, lowest of {r[4]}+ min, up to {r[5]} tries, target {'16:45' if r[6] == 99 else str(r[6]) + 'R'}"
def ln(i, x): return " | ".join(f"{n} n {k.sum()} win {(x[k] > 0).mean():.0%} {x[k].mean():+.2f}R {(x[k] * R[i][k]).mean():+.1f} pts (t {tt(x[k]):+.1f}) W {x[k][x[k] > 0].mean():.1f}R L {x[k][x[k] <= 0].mean():.1f}R risk {np.median(R[i][k]):.0f}" for j, n in ((0, "12-19"), (1, "20-23"), (2, "23-26")) for k in [per[i] == j] if k.sum() > 9)
if A_[0] == "main":
    T, N, S, ok, o, pk = choose(RT, C); A = np.array([s[:5] for s in S]); print(f"{len(S)} rules: positive NQ 2020-23 {np.mean(A[:, 0] > 0):.0%}, judge {np.mean(A[:, 2] > 0):.0%}, 2012-19 {np.mean(A[:, 4] > 0):.0%}; ES {np.mean(A[:, 1] > 0):.0%}, judge {np.mean(A[:, 3] > 0):.0%}; rank agreement NQ {pd.Series(A[:, 0]).corr(pd.Series(A[:, 2]), method='spearman'):+.2f}")
    for n, lab in enumerate(("this end", "other end", "until", "risk", "lowest of", "tries", "target")): print(f"  {lab:10}" + " | ".join(f"{v}: {np.median([s[0] for s in S if s[5][n] == v]):+.1f}/{np.median([s[2] for s in S if s[5][n] == v]):+.1f}" for v in sorted({r[n] for r in GR})))
    for s in ok[:4]: r = s[5]; i = T[r]; x = N[r[-1]][i]; print("\n" + ("PICK " if s is ok[0] else "") + nm(r)); [print(f"  {m} {ln(i[k], x[k])}") for m, k in (("NQ", nq[i]), ("ES", ~nq[i]))]
    i, x = o[:, 0].astype(int), o[:, 1]; v = x * R[i]; eq = np.cumsum(v); print(f"\nchosen again every year (last 5 years), NQ 2019-2026: n {len(x)} win {(x > 0).mean():.0%} {x.mean():+.2f}R {v.mean():+.1f} pts t {tt(x):+.1f}, deepest fall {(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max():.0f}, total {v.sum():.0f} | " + ", ".join(f"{y} {v[yr[i] == y].mean():+.1f} ({(yr[i] == y).sum()})" for y in range(2019, 2027))); print("  last picks: " + " ; ".join(nm(r) for r in pk[-2:]))
else:
    key = pd.factorize(E.m + "_" + E.sn.astype(str) + "_" + (E.e // 10).astype(str) + "_" + np.digitize(RK, (.08, .12, .17)).astype(str) + "_" + (E.day.dt.year * 4 + E.day.dt.quarter).astype(str))[0]; b = np.lexsort((np.arange(len(E)), key)); g = np.random.default_rng(int(A_[1])); X0 = xs - e
    for _ in range(6): a = np.lexsort((g.random(len(E)), key)); ps = np.empty(len(E), int); ps[b] = a; xs = e + X0[ps]; T, N, S, ok, o, pk = choose({t: v[ps] for t, v in RT.items()}, C); print(f"{ok[0][0]:.2f} {ok[0][2]:.2f} {tt(o[:, 1]):.2f}", flush=True)
