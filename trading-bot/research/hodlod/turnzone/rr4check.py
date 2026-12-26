"""Trying to break rr4.py's pick: 90 % / 25 %, 09:30-10:30, stop 40, target 1:4, up to 3 tries. Independent re-run trade by trade; late entry, slippage, sides, tries, neighbours, random days; the last year again on 1-second bars.   python rr4check.py"""
from rr4 import *; W = world("NQ"); X = W["X"]; pr = SG.index((.9, .25, (930, 990)))
def one(q, delay=0, stop=40., tgt=4, tries=3, slip=0., last=1200, bars=None):
    T = []
    for d, e, sn, day in zip(q.d, q.e, q.sn, q.day):
        g = -sn; s = min(stop, .2 * W["u"][d]); H, L, C, O = (X["h"][d], X["l"][d], X["c"][d], X["o"][d]) if g == 1 else (-X["l"][d], -X["h"][d], -X["c"][d], -X["o"][d]); j = e + delay; p0 = O[j]; sec = bars(day, g) if bars else None
        if bars and sec is None: continue
        for k in range(tries):
            if bars: hs, ls, os_ = sec; a = (j - 660) * 60; z = (END - 660) * 60; z = min(z, len(hs)); w = np.flatnonzero(np.isfinite(os_[a:z])); a += w[0]; p = os_[a]; hh, ll = np.nan_to_num(hs[a:z], nan=-1e9), np.nan_to_num(ls[a:z], nan=1e9); ia = np.flatnonzero(ll <= p - s); ib = np.flatnonzero(hh >= p + tgt * s + .25); ia = ia[0] if len(ia) else 10 ** 9; ib = ib[0] if len(ib) else 10 ** 9; ex = (a + ia) // 60 + 660; lose = ia <= ib and ia < 10 ** 9; win = not lose and ib < 10 ** 9; px = p - s; cl = os_[:z][np.isfinite(os_[:z])][-1]
            else: p = O[j]; ia = first((L[j:END] <= p - s)[None])[0]; ib = first((H[j:END] >= p + tgt * s + .25)[None])[0]; ex = j + ia; lose = ia <= ib and ia < 99999; win = not lose and ib < 99999; px = min(p - s, O[ex]) if lose and ia else p - s; cl = C[END - 1]
            v = (px - p if lose else tgt * s if win else cl - p) - CO["NQ"] - slip; T.append((day, d, j, sn, k + 1, v, s, 1 if win else -1 if lose else 0))
            if not lose: break
            nx = next((b * 5 + 5 for b in range(ex // 5, 240) if b * 5 + 5 > ex + 1 and C[b * 5 + 4] > p0), None)
            if nx is None or nx >= last: break
            j = nx
    return pd.DataFrame(T, columns="day d e sn k v s how".split())
PP = (("2016-19", "2016", "2020-01-01"), ("2020-23", "2020-01-01", "2023-07-01"), ("2023-26", "2023-07-01", "2027-01-01"))
def l3(t): return " | ".join(f"{z.v.mean():+.1f} n {len(z)} (t {tt(z.groupby('d').v.sum()):+.1f})" for n, a, b in PP for z in [t[(t.day >= a) & (t.day < b)]])
if __name__ == "__main__":
    q = signals("NQ")[pr]; t = one(q); z = t[t.day >= "2020"]; dd = z.groupby("d").v.sum().values; w = z.v
    print(f"NQ 2020-2026: days {len(dd)}, trades {len(z)}, {len(z) / 84:.1f} a month, win {np.mean(w > 0):.0%} (target {np.mean(z.how == 1):.0%}, stop {np.mean(z.how == -1):.0%}, time {np.mean(z.how == 0):.0%}), avg {w.mean():+.1f} pts ${w.mean() * 2:+.1f}, avg win {w[w > 0].mean():.0f} loss {w[w <= 0].mean():.0f}, worst day {dd.min():.0f}, losing run {max(np.diff(np.flatnonzero(np.r_[True, (w > 0).values, True]))) - 1} trades, deepest fall {fall(dd):.0f} pts, total {w.sum():.0f}, without the best 10 trades {np.sort(w)[:-10].mean():+.1f}; median stop {z.s.median():.0f}, by year median stop " + ", ".join(f"{y} {a.s.median():.0f}" for y, a in z.groupby(z.day.dt.year)))
    print("  judge only: win {:.0%}, avg win {:.0f} loss {:.0f}".format(*(lambda j: ((j > 0).mean(), j[j > 0].mean(), j[j <= 0].mean()))(t[t.day >= "2023-07-01"].v))); print("points a trade: 2016-19 | 2020-23 | 2023-26"); R_ = lambda n, x: print(f"  {n:22}" + l3(x))
    R_("as is", t); R_("buy, low is in", t[t.sn == -1]); R_("sell, high is in", t[t.sn == 1]); [R_(f"try {k}", t[t.k == k]) for k in (1, 2, 3)]; [R_(f"{d} min late", one(q, delay=d)) for d in (1, 2, 5, 10, 15)]; [R_(f"{s} pts more cost", one(q, slip=s)) for s in (1., 2.)]; [R_(f"stop {s}", one(q, stop=s)) for s in (15., 20., 25., 30., 35.)]; [R_(f"target 1:{g}", one(q, tgt=g)) for g in (3, 5, 6, 8, 10)]
    print("  by year " + ", ".join(f"{y} {a.v.sum():+.0f}" for y, a in t.groupby(t.day.dt.year)))
    print("  signal odds next door, judge t by day: " + ", ".join(f"{a:.0%}/{b:.0%} {tt(k.groupby('d').v.sum()):+.1f}" for a, b in ((.86, .25), (.88, .25), (.92, .25), (.94, .25), (.9, .15), (.9, .2), (.9, .3), (.9, .35)) for SG_ in [[(a, b, (930, 990))]] for k in [one((globals().__setitem__('SG', SG_), __import__('rr4').__dict__.__setitem__('SG', SG_), signals('NQ')[0])[2])] for k in [k[k.day >= "2023-07-01"]]))
    F = np.load(os.path.expanduser("~/edge-data/ticks/MNQ_flow_1s_0500.npz"), allow_pickle=True); fd = pd.to_datetime(F["day"].astype(np.int64), unit="D"); fo, fh, fl = (F[k] for k in "ohl"); print("  1-second file", fo.shape, fd[0].date(), fd[-1].date(), "price check", [(round(float(np.nanmedian(fo[i][16200:16260])), 1), round(float(X["o"][W["day"].get_loc(fd[i])][930]), 1)) for i in (5, 100, 200) if fd[i] in W["day"]])
    def bars(day, g): i = fd.get_indexer([day])[0]; return None if i < 0 else tuple(np.asarray(a[i], float) * g for a in ((fh, fl, fo) if g == 1 else (fl, fh, fo)))
    b = one(q, bars=bars, last=1200); a = t[t.d.isin(b.d)]; print(f"  same {b.d.nunique()} days: on minutes {a.v.mean():+.1f} pts ({len(a)} trades, total {a.v.sum():+.0f}), on seconds, out 16:00, {b.v.mean():+.1f} pts ({len(b)} trades, total {b.v.sum():+.0f})")
