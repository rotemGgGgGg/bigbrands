"""Which days to throw away. The day's result = average of 12 rules of manage.py (stop 32, 35, 40; fixed, lock +1R after 3R; 1:8 and 16:45; 3 tries; entering 0, 2, 5 minutes late), so a filter cannot win on one rule's luck.
Every feature known at the signal (isin.py's list + VIX + signal age) x drop the lowest third, the highest third, the lowest half, the highest half; cut points from the years before 2020 - Jun 2023 for the judge, or from the earlier years in the walk-forward.
Chosen: best t of 2020 - Jun 2023 among those that also help in 2016-19. 300 placebos: results shuffled between days of a quarter, whole choice repeated.   python skipdays.py -> skipdays.txt"""
import manage as G; from manage import *; W = world("NQ"); g = np.random.default_rng(3)
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
FULL = pd.read_pickle(f"{TMP}/isin_NQ.pkl"); vx = pd.read_csv("../../loop/fred/VIXCLS.csv"); vx.columns = ["day", "vix"]; vx["day"] = pd.to_datetime(vx.day); vx["vix"] = pd.to_numeric(vx.vix, errors="coerce"); vx = vx.dropna()
for sgn in ((.9, .25, (930, 990)), (.9, .4, (930, 1080))):
    q = signals("NQ")[SG.index(sgn)].reset_index(drop=True); F = frame(q, W); Y = 0
    for s in (32, 35, 40):
        for mg in (("fixed",), ("lock", 3, 1)): Y = Y + sum(runs(F, q.e.values + dl, s, mg)[[3, 5], 2].mean(0) for dl in DL) / 18
    y = Y / q.u.values; Z = q[["d", "e", "sn", "o"]].merge(FULL.drop(columns=["day", "u", "st", "y", "c", "new machine", "t.1", "t.2", "close"]), on=["d", "e", "sn"], how="left"); Z["vix"] = pd.merge_asof(q[["day"]], vx.assign(day=vx.day + pd.Timedelta(days=1)), on="day")["vix"].values; Z["up from 18:00 with trade"] = -Z.k + Z.ds; NM = [c for c in Z if c not in ("d", "sn")]; V = Z[NM].astype(float).values; day = q.day; per = np.where(day < C0, 0, np.where(day < C1, 1, 2)); yy = day.dt.year.values; qt = (yy * 4 + day.dt.quarter).values
    FL = [(f, w) for f in range(len(NM)) for w in ("low third", "high third", "low half", "high half")]
    def keep(f, w, past): v = V[:, f]; c = np.nanquantile(v[past], {"low third": 1 / 3, "high third": 2 / 3}.get(w, .5)); return (v > c) if w.startswith("low") else (v < c) if w != "high half" else (v <= c)
    K1 = [keep(f, w, per <= 1) for f, w in FL]; KY = {t: [keep(f, w, yy < t) for f, w in FL] for t in range(2019, 2027)}
    def go(y):
        S = []
        for n, k in enumerate(K1):
            if (k & (per == 1)).sum() >= 100: S.append((tt(y[k & (per == 1)]), y[k & (per == 0)].mean() - y[per == 0].mean(), n))
        ok = [s for s in S if s[1] > 0]; b = max(ok); o = np.zeros(len(y), bool)
        for t in KY: a = max((tt(y[k & (yy < t)]), n) for n, k in enumerate(KY[t]) if (k & (yy < t)).sum() >= 100)[1]; o |= KY[t][a] & (yy == t)
        j = per == 2; k = K1[b[2]]; return b, y[k & j].mean() - y[j].mean(), y[o].mean() - y[yy >= 2019].mean(), o, S
    b, dj, dw, o, S = go(y); st = lambda k: f"n {k.sum()} {y[k].mean() * 100:+.1f} (t {tt(y[k]):+.1f})"; print(f"\n=== signal {sgn}, % of sigma a day\n  all days: " + " | ".join(st(per == p) for p in (0, 1, 2)))
    R = []
    for n, (f, w) in enumerate(FL): k = K1[n]; R.append((min(y[k & (per == p)].mean() - y[~k & (per == p)].mean() for p in (0, 1)), n))
    ju = [y[k & (per == 2)].mean() - y[per == 2].mean() for k in K1]; ch = [y[k & (per == 1)].mean() - y[per == 1].mean() for k in K1]; ol = [y[k & (per == 0)].mean() - y[per == 0].mean() for k in K1]; print(f"  {len(FL)} filters, does the gain repeat? rank agreement 2020-23 - judge {pd.Series(ch).corr(pd.Series(ju), method='spearman'):+.2f}, 2016-19 - judge {pd.Series(ol).corr(pd.Series(ju), method='spearman'):+.2f}, 2016-19 - 2020-23 {pd.Series(ol).corr(pd.Series(ch), method='spearman'):+.2f}")
    for lab, lst in (("PICK first, then next by t", sorted([s for s in S if s[1] > 0], reverse=True)[:6]), ("help most in both early periods", sorted(R, reverse=True)[:6])): print("  " + lab); [print(f"    drop {FL[s[-1]][1]:10} of {NM[FL[s[-1]][0]]:24} " + " | ".join(st(K1[s[-1]] & (per == p)) for p in (0, 1, 2))) for s in lst]
    P = []
    for _ in range(300): a, c = np.lexsort((g.random(len(y)), qt)), np.lexsort((np.arange(len(y)), qt)); z = np.empty(len(y)); z[c] = y[a]; r = go(z); P.append((r[1], r[2]))
    P = np.array(P); print(f"  gain of the pick in the judge {dj * 100:+.1f}, better than {np.mean(dj > P[:, 0]):.0%} of placebos; chosen every year: kept n {o.sum()} {y[o].mean() * 100:+.1f} (t {tt(y[o]):+.1f}) against all days {y[yy >= 2019].mean() * 100:+.1f} (t {tt(y[yy >= 2019]):+.1f}), better than {np.mean(dw > P[:, 1]):.0%}")
