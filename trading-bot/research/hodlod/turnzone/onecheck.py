"""Trying to break oneside.py's pick (this end 90 %+, other end at most 25 %, before 12:00, to 16:45).   python onecheck.py main | placebo"""
import sys, io, contextlib; A_ = sys.argv[1]
src = open("oneside.py", encoding="utf-8").read().split("S = sorted(")[0]; exec(src)
def run(q, m, st=None, tg=99, delay=0, exit_=1365, be=False):                              # re-run of the trades straight from the minutes, independent of isin.py
    W = world(m); X = W["X"]; o = []
    for d, e, sn, u, s0, c in zip(q.d, q.e, q.sn, q.u, q.st, q.c):
        g = -sn; e = e + delay; H, Lo, C, O = (X["h"][d], X["l"][d], X["c"][d], X["o"][d]) if g == 1 else (-X["l"][d], -X["h"][d], -X["c"][d], -X["o"][d]); p = O[e]; s = s0 if st is None else st; a = np.flatnonzero(Lo[e:exit_] <= p - s * u); b = np.flatnonzero(H[e:exit_] >= p + tg * u) if tg < 99 else []; ia = a[0] if len(a) else 9999; ib = b[0] if len(b) else 9999
        o.append(((-s if ia <= ib and ia < 9999 else tg if ib < 9999 else (C[exit_ - 1] - p) / u) - c) * u)
    return np.array(o)
yq = E.day.dt.year * 4 + E.day.dt.quarter; P = T[(.9, .25, 1080, "old map")]
def f(v, q): return f"{v.mean():+.1f} (t {tt(v / q.u.values):+.1f})"
def three(v, q): return " | ".join(f(v[(q.per == j).values], q[q.per == j]) for j in (0, 1, 2))
if A_ == "main":
    for m in ("NQ", "ES", "GOLD"):
        q = P[P.m == m].sort_values("day"); v = run(q, m); w = v[(q.per > 0).values]; z = q[q.per > 0]; eq = w.cumsum(); dd = (np.maximum.accumulate(eq) - eq).max(); lose = max(np.diff(np.flatnonzero(np.r_[True, w > 0, True]))) - 1
        print(f"\n=== {m} 2020-2026: n {len(w)}, win {np.mean(w > 0):.0%}, {w.mean():+.1f} pts ${w.mean() * USD[m]:+.1f}, avg win {w[w > 0].mean():.0f} loss {w[w <= 0].mean():.0f}, worst {w.min():.0f}, stop hit {np.mean(z.close <= -z.st + 1e-6):.0%}, median stop {(z.st * z.u).median():.0f}, deepest fall {dd:.0f} pts = ${dd * USD[m]:.0f}, total ${w.sum() * USD[m]:.0f}, losing run {lose}, median time {int(z.e.median() // 60 + 18) % 24}:{int(z.e.median() % 60):02d}\n  same as isin.py: {np.allclose(v, (q.x * q.u).values, atol=.3)}; without the best 10 trades {np.sort(w)[:-10].mean():+.1f}")
        print("  2016-19 | 2020-23 | 2023-26, points\n  as is            " + three(v, q))
        for n, k in (("buy (low is in)", -1), ("sell (high is in)", 1)): a = (q.sn == k).values; print(f"  {n:17}" + three(v[a], q[a]))
        for n, kw in (("5 minutes late", dict(delay=5)), ("15 minutes late", dict(delay=15)), ("out 15:55", dict(exit_=1315)), ("stop .5 sigma", dict(st=.5)), ("stop .3 sigma", dict(st=.3)), ("target 1 sigma", dict(tg=1)), ("target .5 sigma", dict(tg=.5))): print(f"  {n:17}" + three(run(q, m, **kw), q))
        print(f"  {'+2 ticks cost':17}" + three(v - {"NQ": .5, "ES": .5, "GOLD": .2}[m], q)); y = q.day.dt.year.values; print("  by year " + ", ".join(f"{t} {v[y == t].mean():+.0f} ({(y == t).sum()})" for t in np.unique(y)))
        h = q.e.values; print("  by hour " + ", ".join(f"{n} {f(v[k], q[k])} n {k.sum()}" for n, a, b in (("before 09:30", 0, 930), ("09:30-10:30", 930, 990), ("10:30-12", 990, 1080)) for k in [(h >= a) & (h < b) & (q.per > 0).values] if k.sum() > 9))
    print("\nneighbours, NQ then ES, t 2020-23 / judge"); 
    for a in (.8, .85, .9, .93, .95): print(f"  this end {a:.0%}: " + "  ".join(f"other {b:.0%} " + " ".join(f"{tt(r.x[r.per == 1]):+.1f}/{tt(r.x[r.per == 2]):+.1f}" for m in ("NQ", "ES") for r in [q[q.m == m]]) for b in (.15, .25, .35, .5) for q in [take((a, b, 1080, "old map"))]))
else:
    E = E.reset_index(drop=True); T = {r: take(r).index.values for r in GR}; key = pd.factorize(E.m + "_" + E.e.astype(str) + "_" + E.sn.astype(str) + "_" + yq.reset_index(drop=True).astype(str))[0]; x = E.x.values; b = np.lexsort((np.arange(len(E)), key)); per, isg, nq = E.per.values, (E.m == "GOLD").values, (E.m == "NQ").values; yr = E.day.dt.year.values
    def go(x):
        c = {r: tt(x[i[(per[i] == 1) & ~isg[i]]]) for r, i in T.items() if ((per[i] == 1) & ~isg[i]).sum() >= 150}; r = max(c, key=c.get); i = T[r]; j = i[(per[i] == 2) & nq[i]]; k = i[(per[i] == 2) & ~isg[i]]; o = []
        for y in range(2019, 2027): r2 = max(((tt(x[a]), n) for n, i2 in enumerate(T.values()) for a in [i2[(yr[i2] < y) & ~isg[i2]]] if len(a) >= 150))[1]; i2 = list(T.values())[r2]; o.append(i2[(yr[i2] == y) & nq[i2]])
        o = np.concatenate(o); return c[r], tt(x[j]), tt(x[k]), tt(x[o])
    R0 = go(x); g = np.random.default_rng(int(sys.argv[2])); R = []
    dd = pd.factorize(E.day)[0]
    for _ in range(50): z = np.empty(len(x)); sh = g.random(dd.max() + 1)[dd]; a = np.lexsort((sh, key)); z[b] = x[a]; R.append(go(z))   # whole days swapped inside the quarter
    print(np.round(R0, 2).tolist()); np.save(f"{TMP}/onepl{sys.argv[2]}.npy", np.array(R))
