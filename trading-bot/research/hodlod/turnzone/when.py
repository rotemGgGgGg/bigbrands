"""WHEN is the day's low (high) easiest to catch, and does buying there pay? Every 5 minutes: the low is fresh (made in the last 30 minutes) and price is 0-.05, .05-.15 or .15-.3 sigma off it. Buy the next open, stop .03 sigma under the low (at least .05 away), target 2R, 4R or 16:45.
Low of the whole day (18:00) or of the New York session (09:30). States: hour x distance x how far the low is from the open. First time a day, side and state. Rules: choose 2020 - Jun 2023, judge Jul 2023 - 2026, 2012-19 second judge; random = same minute, side, stop on other days of the quarter.   python when.py NQ -> when_NQ.txt"""
from zones import *; HB = (60, 360, 540, 750, 870, 930, 960, 990, 1050, 1140, 1230, 1290); HN = ("19-00", "00-03", "03-06:30", "06:30-08:30", "08:30-09:30", "09:30-10", "10-10:30", "10:30-11:30", "11:30-13", "13-14:30", "14:30-15:30"); DB = (0, .05, .15, .3); KB = (0, .4, .9, 9); TG = (2, 4, 99)
def rows(m):
    W = world(m); u = W["u"]; day = W["day"]; out = []; n = len(u); ok = np.flatnonzero(day >= pd.Timestamp("2012-07-01"))
    for sn in (-1, 1):
        g = -sn; X = W["X"]; H, L = (X["h"], X["l"]) if g == 1 else (-X["l"], -X["h"]); C, O_ = X["c"] * g, X["o"] * g
        for kind, s0 in (("day", 0), ("NY", 930)):
            run = np.full((n, M1), np.nan); run[:, s0:] = np.minimum.accumulate(L[:, s0:], 1); rh = np.full((n, M1), np.nan); rh[:, s0:] = np.maximum.accumulate(H[:, s0:], 1); new = np.zeros((n, M1), bool); new[:, s0] = True; new[:, s0 + 1:] = L[:, s0 + 1:] < run[:, s0:-1]; la = np.maximum.accumulate(np.where(new, np.arange(M1)[None], 0), 1); dl = np.minimum.accumulate(L, 1)
            fin = run[:, END - 1]
            for e in range(max(60, s0 + 10), 1290, 5):
                lo = run[ok, e - 1]; age = e - 1 - la[ok, e - 1]; c = C[ok, e - 1]; U = u[ok]; ds = (c - lo) / U; k = (age <= 30) & (ds < .3)
                if kind == "NY": k &= dl[ok, e - 1] < lo                                     # only when it is not also the low of the whole day
                q = ok[k]
                if not len(q): continue
                lo, U = lo[k], u[q]; px = O_[q, e]; st = np.maximum((px - lo) / U + .03, .05); l = e // 5 - 1; h, lw = H[q, e:END], L[q, e:END]; P = px[:, None]; mf = np.maximum.accumulate((h - P) / U[:, None], 1); ma = np.maximum.accumulate((P - lw) / U[:, None], 1); T_ = mf.shape[1]; a = (ma < st[:, None]).sum(1); cl = (C[q, END - 1] - px) / U; D = {}
                for t in TG: b = (mf < (t * st)[:, None]).sum(1) if t < 99 else np.full(len(q), T_ + 1); D[f"g{t}"] = np.where((a <= b) & (a < T_), -st, np.where(b < T_, t * st, cl))
                f = dict(d=q, day=day[q], sn=sn, kind=kind, e=e, st=st, u=U, held=fin[q] >= lo, ds=ds[k], age=age[k], k=(O_[q, s0] - lo) / U, oth=(rh[q, e - 1] - lo) / U, wild=W["w"][q, l], p=(W["pl"] if sn == -1 else W["ph"])[q, l], k18=(O_[q, 0] - lo) / U, dayl=(lo - dl[q, e - 1]) / U, dow=day.weekday.values[q], sig=W["sg"][q], y1=(O_[q, 0] - C[np.maximum(q - 1, 0), 0]) / U, y5=(O_[q, 0] - C[np.maximum(q - 5, 0), 0]) / U)
                for v in (5, 15, 30, 60, 240): f[f"v{v}"] = (C[q, max(e - 1 - v, 0)] - C[q, e - 1]) / U
                out.append(pd.DataFrame({**f, **D}))
    E = pd.concat(out, ignore_index=True); E["c"] = CO[m] / E.u; E["hb"] = np.digitize(E.e, HB) - 1; E["db"] = np.digitize(E.ds, DB) - 1; E["kb"] = np.digitize(E.k, KB) - 1; E.to_pickle(f"{TMP}/when_{m}.pkl"); return E
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
PR = (("choose", 1), ("2012-19", 0), ("JUDGE", 2))
if __name__ == "__main__":
    m = sys.argv[1]; E = rows(m); E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); F = E.sort_values("e", kind="stable"); print(f"=== {m}: gross / net in % of the day's sigma, buying to 16:45, first time per hour block; held = that low stayed the low until 16:45")
    for kind in ("day", "NY"):
        print(f"\n{'low of the whole day' if kind == 'day' else 'low of the New York session above the low of the day'}: 2012-19 | 2020-23 | 2023-26")
        for h in range(len(HN)):
            q = F[(F.kind == kind) & (F.hb == h)].groupby(["d", "sn"]).head(1)
            if len(q) > 300: print(f"  {HN[h]:12}" + " | ".join(f"n {len(r):4d} held {r.held.mean():.0%} gross {r.g99.mean() * 100:+5.1f} (t {tt(r.g99):+.1f}) net {(r.g99 - r.c).mean() * 100:+5.1f}" for i in (0, 1, 2) for r in [q[q.per == i]]))
    Q = []
    for (kind, h, d, k), r in F.groupby(["kind", "hb", "db", "kb"]):
        r = r.groupby(["d", "sn"]).head(1)
        for sd in (0, -1, 1):
            z = r if sd == 0 else r[r.sn == sd]
            if (z.per == 1).sum() >= 60:
                for t in TG: Q.append((tt((z[f"g{t}"] - z.c)[z.per == 1]), f"{kind} | {HN[h]} | price {DB[d]}-{DB[d + 1]} off | low {KB[k]}-{KB[k + 1]} from open | {'both' if sd == 0 else 'lows' if sd == -1 else 'highs'} | {'close' if t == 99 else str(t) + 'R'}", z, t))
    Q.sort(key=lambda x: -x[0]); mean = lambda z, t, i: (z[f"g{t}"] - z.c)[z.per == i].mean(); a, b, c = ([mean(z, t, i) for _, _, z, t in Q] for i in (1, 0, 2)); print(f"\n{len(Q)} states: make money choose {np.mean(np.array(a) > 0):.0%}, 2012-19 {np.mean(np.array(b) > 0):.0%}, judge {np.mean(np.array(c) > 0):.0%}; rank agreement choose-judge {pd.Series(a).corr(pd.Series(c), method='spearman'):+.2f}, 2012-19 - judge {pd.Series(b).corr(pd.Series(c), method='spearman'):+.2f}\nbest while choosing (first = PICK)")
    for t0, n, z, t in Q[:5]: print("  " + n + "\n      " + " | ".join(f"{pn} n {len(r)} held {r.held.mean():.0%} win {(x > 0).mean():.0%} {(x * r.u).mean():+.1f} pts ${(x * r.u).mean() * USD[m]:+.1f} t {tt(x):+.1f}" for pn, i in PR for r in [z[z.per == i]] for x in [r[f"g{t}"] - r.c]))
    q8 = {n: c_ for (_, n, _, _), c_ in zip(Q, c)}; s = sorted(zip(a, b, c, [x[1] for x in Q], [len(x[2]) for x in Q]), key=lambda r: -min(r[0], r[1])); print("best in BOTH 2020-23 and 2012-19, then the judge (% of sigma net)"); [print(f"  {r[0] * 100:+.1f} {r[1] * 100:+.1f} -> {r[2] * 100:+.1f}  {r[3]} (n {r[4]})") for r in s[:8]]
