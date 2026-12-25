"""Time to the first payout, honestly: every size plan is averaged over 16 range ends (09:50-10:20), not taken at 10:05. Two $300 accounts at most, 24 months of random weeks.
Size for a trade = plan size x weight; weight by the age of the level (fresh under 10 minutes, old 10+).   python oldmoney.py -> oldmoney.txt"""
import numpy as np, pandas as pd, more as M, smart as Z, simple as S, moreold as MO, agecheck as A, oldlevel as L; from multiprocessing import Pool
ENDS = list(range(590, 621, 2)) + [605]; WK = {}
def weeks(b, wf, wo):
    if b not in WK: T = MO.tr(525, b, 0, 720, False, True); WK[b] = T, A.age(L.data("NQ"), T, b)
    T, a = WK[b]; w = np.where(a >= 10, wo, wf); d = M.Z()["days"][T[:, 0].astype(int)]; mon = d - pd.to_timedelta(d.weekday, "D"); al = pd.date_range("2023-10-23", "2026-11-23", freq="7D"); o = {x: [] for x in al}; k = T[:, 6]; W = np.clip(T[:, 7], 0, 251); dd = (k + 1) * W - 20 * k * (k + 1) / 2 + M.FEE * (k + 1); p = T[:, 4]
    for i in np.flatnonzero(w > 0):
        t = (p[i] * w[i], max(dd[i], -p[i]) * w[i], max(p[i], 0) * w[i]); c = o[mon[i]]; q = int(d[i].weekday()); c[-1][1].append(t) if c and c[-1][0] == q else c.append((q, [t]))
    return list(o.values()), np.asarray(al >= M.MID)
def job(a):
    b, (wf, wo), e1, cap, div = a; V, last = weeks(b, wf, wo); pl = (*S.table((e1, (5, 7, 10), 5, div, cap)), 1 if cap > 4750 else 0); r = np.random.default_rng(b); out = []
    for ix in (np.arange(len(V)), np.flatnonzero(last)): out.append([Z.play([(7 * j + q, t) for j, i in enumerate(r.choice(ix, 104)) for q, t in V[i]], pl) for _ in range(120)])
    return a, out
if __name__ == "__main__":
    P = [(m, (e,) * 3, c, d) for m in ((1, 1), (0, 1), (0, 1.5), (0, 2), (.5, 1), (.5, 1.5)) for e in (5, 8, 10, 15) for c, d in ((4750, 1000), (15000, 1000), (15000, 1500))]
    with Pool(12) as p: R = dict(p.imap_unordered(job, [(b, *q) for q in P for b in ENDS], 4))
    res = []
    for q in P: res.append((q, [Z.sm(sum((R[(b, *q)][i] for b in ENDS[:16]), [])) for i in (0, 1)], [Z.sm(R[(605, *q)][i]) for i in (0, 1)]))
    g = lambda s: f"1st payout mo {s['first'] if s['first']<99 else np.nan:4.1f}, by 6/9/12: {s['p6']:3.0%} {s['p9']:3.0%} {s['p12']:3.0%}, ever {s['any']:3.0%}, burned 1+ {s['burn1']:3.0%} both {s['burn2']:3.0%}, 24 mo mean ${s['n24']:,.0f} median ${s['m24']:,.0f}, yr2 ${s['y2']:,.0f}/mo"
    def show(t, L): print("\n" + t); [print(f"weights fresh {q[0][0]} old {q[0][1]}, evaluation {q[1][0]}, keep ${q[2]}, 1 per ${q[3]}\n   average of ends, all weeks: {g(s[0])}\n   average of ends, last year: {g(s[1])}\n   10:05 only, all weeks:      {g(x[0])}") for q, s, x in L]
    show("current plan (all trades the same size)", [r for r in res if r[0][0] == (1, 1) and r[0][1][0] == 10 and r[0][3] == 1000]); show("most likely to be paid within 12 months (all weeks)", sorted(res, key=lambda r: -r[1][0]["p12"])[:4]); show("most money (all weeks)", sorted(res, key=lambda r: -r[1][0]["n24"])[:4]); show("fewest double burns, with payouts in 50 %+", sorted([r for r in res if r[1][0]["any"] > .5], key=lambda r: r[1][0]["burn2"])[:3])
