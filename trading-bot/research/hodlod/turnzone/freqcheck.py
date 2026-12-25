"""freqsel.py's pick, trade by trade in separate code: 85 % / 15 %, 09:30-11:00, price with us over the last 30 minutes, up to 3 a day, stop 35, stop to entry after 2R, out 16:45. Late entry, cost, sides, years, months, neighbours, 1-second bars.   python freqcheck.py"""
import os; from freq import *
W = world("NQ"); d = days(W); P = parts(W, d); D = W["day"][d]; U = W["u"][d]; X = W["X"]; tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
F_ = np.load(os.path.expanduser("~/edge-data/ticks/MNQ_flow_1s_0500.npz"), allow_pickle=True); fd = pd.to_datetime(F_["day"].astype(np.int64), unit="D"); FO, FH, FL = (F_[k] for k in "ohl")
def run(M=None, stop=35., n=3, be=2., delay=0, sec=False, end=END, tgt=None, cost=1.45, lock=0.):
    M = mask(P, (3, 0, 3, 2)) if M is None else M; T = []
    for i in np.flatnonzero((M[0] | M[1]).any(1)):
        s = min(stop, .2 * U[i]); free = 0; k = 0
        if sec:
            fi = fd.get_indexer([D[i]])[0]
            if fi < 0: continue
        for t in np.flatnonzero(M[0][i] | M[1][i]):
            if t + S0 < free or k >= n: continue
            g = 1 if M[0][i, t] else -1; e = (t + S0) * 5 + delay
            if sec: a = (e - 660) * 60; o, h, l = (np.asarray(z[fi], float) * g for z in ((FO, FH, FL) if g == 1 else (FO, FL, FH))); ok = np.flatnonzero(np.isfinite(o[a:(end - 660) * 60])) + a; o, h, l, mn = o[ok], h[ok], l[ok], ok // 60 + 660; last = o[-1]
            else: r = d[i]; o, h, l = (X[z][r, e:end].astype(float) * g for z in (("o", "h", "l") if g == 1 else ("o", "l", "h"))); mn = np.arange(e, end); last = X["c"][r, end - 1] * g
            p = o[0]; st = p - s; up = False; x = None
            for q in range(len(o)):
                if l[q] <= st: x = (min(st, o[q]) if q else st) - p; break
                if tgt and h[q] >= p + tgt * s + .25: x = tgt * s; break
                if not up and h[q] >= p + be * s: st = p + lock * s; up = True
            if x is None: x = last - p; free = 999
            else: free = mn[q] // 5 + 1
            k += 1; T.append((D[i], k, g, e, x - cost, s, U[i], "full stop" if not up and free < 999 else "back to entry" if free < 999 and x < .5 * s else "win"))
    return pd.DataFrame(T, columns="day k g e v s u how".split())
PP = (("2016-19", "2016", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("JUDGE", "2023-07-01", "2027-01-01"), ("last 12 months", "2025-12-15", "2027-01-01")); cut = lambda t: [(n, t[(t.day >= a) & (t.day < b)], (D[(D >= a) & (D < b)])) for n, a, b in PP]; dt = lambda z: tt((z.v / z.u).groupby(z.day).sum()); L4 = lambda t: " | ".join(f"{z.v.mean():+.1f} (t {dt(z):+.1f}, {len(z) / len(q) * 21:.0f}/m)" for _, z, q in cut(t))
def full(t):
    for n, z, q in cut(t): v = z.v.values; w = v > 0; c = np.cumsum(np.r_[0, z.groupby("day").v.sum()]); m = z.groupby(z.day.dt.to_period("M")).agg(n=("v", "size"), v=("v", "sum")); h = z.how.value_counts(normalize=True); print(f"  {n:15} {len(v)} trades, {len(v) / len(q) * 21:.0f} a month (min {m.n.min()}, max {m.n.max()}) | win {w.mean():.0%}, full stop {h.get('full stop', 0):.0%}, back to entry {h.get('back to entry', 0):.0%} | avg win {v[w].mean():.0f} = 1:{v[w].mean() / z.s[w].mean():.1f} of the stop, avg loss {v[~w].mean():.0f} | {v.mean():+.1f} pts | t {dt(z):+.1f} | fall {(np.maximum.accumulate(c) - c).max():.0f} | losing run {np.diff(np.flatnonzero(np.r_[True, w, True])).max() - 1} | months up {np.mean(m.v > 0):.0%} | without best 10 {np.sort(v)[:-10].mean():+.1f}")
if __name__ == "__main__":
    t = run(); print("PICK"); full(t); print("  by year " + ", ".join(f"{y} {z.v.sum():+.0f}" for y, z in t.groupby(t.day.dt.year))); print("\npts a trade 2016-19 | 2020-23 | judge | last 12 months"); R = lambda n, x: print(f"  {n:34}" + L4(x)); R("as is", t); R("buy", t[t.g == 1]); R("sell", t[t.g == -1]); [R(f"trade {k} of the day", t[t.k == k]) for k in (1, 2, 3)]; [R(f"{x} min late", run(delay=x)) for x in (1, 2, 3, 5)]; [R(f"cost +{x}", run(cost=1.45 + x)) for x in (1, 2)]; [R(f"stop {x}", run(stop=x)) for x in (20, 25, 28, 30, 32, 33, 38, 40)]; [R(f"to entry after {x}R", run(be=x)) for x in (1, 1.5, 3, 4, 99)]; [R(f"+1R locked after {x}R", run(be=x, lock=1.)) for x in (2, 3, 4)]; [R(f"target 1:{x}", run(tgt=x)) for x in (4, 5, 6, 8, 10, 15)]; [R(f"up to {x} a day", run(n=x)) for x in (1, 2, 4, 5, 8)]; [R(f"out {(x // 60 + 18) % 24}:{x % 60:02d}", run(end=x)) for x in (1230, 1290, 1320)]
    for a, b, w, tr in ((2, 0, 3, 2), (3, 1, 3, 2), (2, 1, 3, 2), (3, 0, 3, 0), (3, 0, 4, 2), (3, 0, 5, 2)): R(f"{PA[a]:.0%}/{PB[b]:.0%} {WN[w]} {'with us' if tr else 'any'}", run(mask(P, (a, b, w, tr))))
    for x in (0, 1, 2, 3, 5): s = run(delay=x, sec=True, end=1320); m = run(delay=x, end=1320); m = m[m.day.isin(s.day)]; print(f"  1-second bars, last year, {s.day.nunique()} days, out 16:00, {x} min late: {s.v.mean():+.1f} pts ({len(s)} trades, total {s.v.sum():+.0f}, win {np.mean(s.v > 0):.0%}) | minutes {m.v.mean():+.1f} ({len(m)})")
    print("\nOTHER LEAD: 85 % / 25 %, any hour 18:30-15:30, price against us last 30 minutes, 2 a day, stop 25, entry after 2R, 1:6"); M = mask(P, (3, 1, 0, 1)); o = run(M, 25., 2, tgt=6); full(o); [R(f"{x} min late", run(M, 25., 2, tgt=6, delay=x)) for x in (1, 2, 3, 5)]; print("  by year " + ", ".join(f"{y} {z.v.sum():+.0f}" for y, z in o.groupby(o.day.dt.year)))
    print("\nMORE TRADES: 75 % / 25 %, else the same"); z = run(mask(P, (2, 1, 3, 2))); full(z); print("  by year " + ", ".join(f"{y} {a.v.sum():+.0f}" for y, a in z.groupby(z.day.dt.year)))
    for n, x in (("pick", t), ("75/25", z)): m = x[x.day >= "2023-07"]; m = m.groupby(m.day.dt.to_period("M")).size().iloc[:-1]; print(f"  {n}: judge months with under 15 trades {np.mean(m < 15):.0%} of {len(m)}, over 120: {(m > 120).sum()}")
