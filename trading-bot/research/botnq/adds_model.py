"""ADDS: touch entry of 1 unit; price goes X against -> add an equal unit (again at 2X if two adds); everything out at average + TP; stop SL from
the FIRST entry closes everything. Same rules on real ticks (Dec 2025 - Dec 2026) and on 38 months of 1-minute bars (stop first in a bar; the
target that an add has just lowered counts in the same bar only if the bar closes beyond it).
    python botnq/adds_model.py 0..3 (tick paths), then: python botnq/adds_model.py sum -> botnq/adds_model.md      (BT_TMP = scratch folder)"""
import os, sys, glob, pickle, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
TD = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks"); TMP = os.environ["BT_TMP"]
XS, TPS, SLS = (3, 5, 8, 10, 13, 15, 20, 30), (2, 2.5, 3, 4, 5), (30, 40, 50, 60, 95)
GRID = [(0, 0, tp, sl) for tp in TPS for sl in SLS] + [(x, k, tp, sl) for x in XS for k in (1, 2) for tp in TPS for sl in SLS if x * k < sl]
if sys.argv[1] != "sum":
    z = np.load(sorted(glob.glob(os.path.join(TD, "MNQ *.Last.npz")))[int(sys.argv[1])]); t = z["t"]; p = z["p"].astype(np.float32); R = []
    at = lambda d, m: np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value)
    d0, d1 = (pd.Timestamp(int(x), tz="UTC").tz_convert("America/New_York").tz_localize(None).normalize() for x in (t[0], t[-1]))
    for d in pd.bdate_range(d0, d1):
        e = at(d, 960); vol = e - at(d, 0)
        if vol < 20000: continue
        for bot, a, b, u in ((1, 0, 360, 600), (2, 540, 605, 780)):
            i, j, k = at(d, a), at(d, b), at(d, u)
            if j - i < 100 or k - j < 100: continue
            hi, lo = float(p[i:j].max()), float(p[i:j].min()); w = p[j:k]
            for s, hit in ((1, w >= hi), (-1, w <= lo)):
                if not hit.any(): continue
                m = j + int(hit.argmax()); x = (p[m:e] - p[m]) * s; end = [int(q.argmax()) for q in (x >= 5.25, x <= -95) if q.any()]
                if end: x = x[:min(end) + 1]
                R.append((d, vol, bot, s, x[np.r_[True, x[1:] != x[:-1]]]))
    with open(os.path.join(TMP, "ap" + sys.argv[1] + ".pkl"), "wb") as fo: pickle.dump(R, fo)
    print(len(R)); sys.exit()
OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
SRC = open(os.path.join(H, "exit_fit.py"), encoding="utf8").read().split('say(f"trades {T.d.min()')[0]
SRC = SRC.replace("(1, hh[w] > hi, hi), (-1, ll[w] < lo, lo)", "(1, hh[w] >= hi, hi), (-1, ll[w] <= lo, lo)").replace("max(lv + .25, oo[k])", "max(lv, oo[k])").replace("min(lv - .25, oo[k])", "min(lv, oo[k])")
SRC = SRC.replace("dd.append((rec,", "rec.update(cl=(cc[k:en] - px) * s); dd.append((rec,")
G_ = {"__file__": os.path.join(H, "exit_fit.py"), "__name__": "x"}; exec(SRC, G_); T, FR, GR, F, G, n = (G_[k] for k in ("T", "FR", "GR", "F", "G", "n")); CL = T.cl.values
def bars(i, X, k, tp, sl):
    """pnl in points x units of the first size, adds made, minutes to the exit"""
    f, g, c = FR[i], GR[i], CL[i]; u, S = 1, 0.0
    a, b = np.searchsorted(F[i], tp), np.searchsorted(G[i], X if k else sl)
    if a < b: return tp, 0, a
    for m in range(b, len(f)):
        if g[m] >= sl:
            while u <= k: S -= X * u; u += 1
            return -sl * u - S, u - 1, m
        if f[m] >= S / u + tp: return tp * u, u - 1, m                       # target of the size already on: out in this bar whichever came first
        new = False
        while u <= k and g[m] >= X * u: S -= X * u; u += 1; new = True
        if new and c[m] >= S / u + tp: return tp * u, u - 1, m
    return c[-1] * u - S, u - 1, len(f) - 1
def ticks(x, X, k, tp, sl):
    st = np.flatnonzero(x <= -sl); e = st[0] if len(st) else len(x); u, S, a = 1, 0.0, 0
    while True:
        nx = np.flatnonzero(x[a:e] <= -X * u) if u <= k else np.array([], int); b = a + nx[0] if len(nx) else e
        if (x[a:b] >= S / u + tp + .25).any(): return tp * u, u - 1
        if not len(nx):
            if e == len(x): return float(x[-1]) * u - S, u - 1
            while u <= k and X * u <= -x[e]: S -= X * u; u += 1
            return float(x[e]) * u - S, u - 1
        S -= X * u; u += 1; a = b
R = []
for i in range(4):
    with open(os.path.join(TMP, "ap" + str(i) + ".pkl"), "rb") as fi: R += pickle.load(fi)
vm = {}
for r in R: vm[r[0]] = max(vm.get(r[0], 0), r[1])
R = [r for r in R if r[1] == vm[r[0]]]
J = (T.d >= "2025-07-25").values & (T.d <= "2026-12-15").values; HOL = T.d.isin(pd.to_datetime(["2026-11-26", "2026-11-27"])).values
LV = (T.d >= "2026-11-12").values & (T.d <= "2026-12-15").values & ~HOL; d16 = np.flatnonzero(T.d == pd.Timestamp("2026-12-16"))
CAL = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640}
y = np.array(list(CAL.values())); ymd = [np.flatnonzero(T.d == pd.Timestamp(2026, 11, k)) for k in CAL]
mn = lambda s: int(s[:2]) * 60 + int(s[3:]) - 420; his = []
for t in pd.read_csv(os.path.join(H, "trades_exact.csv")).itertuples():
    w = np.flatnonzero((T.d == pd.Timestamp(t.date)) & (T.s == (1 if t.side == "long" else -1)) & (T.m >= mn(t.t0)) & (T.m <= mn(t.t1))); his += list(w[:1])
rows = []
for X, k, tp, sl in GRID:
    v, ad, mi = np.array([bars(i, X, k, tp, sl) for i in range(n)], float).T; q = np.array([ticks(z[4], X, k, tp, sl) for z in R], float); L = v <= 0
    p16 = v[d16].sum(); u = -3515.18 / p16 if p16 < 0 else np.nan; day = np.array([v[w].sum() for w in ymd])
    rows.append(dict(X=X, k=k, tp=tp, sl=sl, los=L.sum() * 1777 / n, jul=L[J].sum(), live=L[LV].sum(), ok16=list(L[d16]) == [True, False, False] and 5 <= mi[d16[0]] <= 6, units=v.sum(),
        ratio=-v[L].mean() / v[~L].mean() if L.any() else np.nan, usd=u, tot=v.sum() * u * 1777 / n, added=(ad > 0).mean(), hisadd=sum(ad[i] > 0 for i in his), corr=np.corrcoef(day, y)[0, 1] if day.std() > 0 else np.nan, tl=(q[:, 0] <= 0).sum(), tu=q[:, 0].sum()))
D = pd.DataFrame(rows); base = D[D.k == 0]; A = D[D.k > 0]; O = A[A.ok16]
fm = lambda r: f"   X {r.X:2.0f}, {r.k:.0f} adds, +{r.tp:g} from average, stop {r.sl:.0f} | losers {r.los:3.0f}, since Jul 2025 {r.jul:2.0f}, 12 Nov-15 Dec {r.live:.0f} | loser = {r.ratio:3.0f} winners | 16 Dec {'ok' if r.ok16 else 'no'}: ${r.usd:4.0f} a point -> 38 months ${r.tot:+9,.0f} | ticks {r.tl:3.0f} losers, {r.tu:+6.0f} unit-pts | {r.added:4.0%} of trades add"
say(f"{len(D)} cells ({len(base)} without adds) | bars {n} trades in 38 months, losers scaled to his 1,777 | ticks {len(R)} trades")
say("\n## no adds, stop <= 60, fewest losers:"); [say(fm(r)) for r in base[base.sl <= 60].sort_values("los").head(4).itertuples()]
say(f"\n## with adds: {len(A)} cells, {len(O)} give 16 Dec (loss in the 06:08-06:09 bar, then two wins)"); say("   fewest losers among them:"); [say(fm(r)) for r in O.sort_values("los").head(8).itertuples()]
say("   closest to $146,000 when 16 Dec sets the size:"); [say(fm(r)) for r in O.iloc[np.log(O.tot.clip(lower=1) / 146000).abs().argsort().values].head(8).itertuples()]
say("\n## acceptance"); c1 = D.los.between(15, 30); c2 = D.tot.between(100000, 200000); c3 = D.jul <= 2
for nm, m in (("16 Dec fits", D.ok16), ("15-30 losers", c1), ("$100-200k at the 16 Dec size", c2), ("at most 2 losers since Jul 2025", c3), ("16 Dec + 15-30 losers", D.ok16 & c1), ("16 Dec + $100-200k", D.ok16 & c2), ("16 Dec + losers + money", D.ok16 & c1 & c2), ("all four", D.ok16 & c1 & c2 & c3)): say(f"   {nm:40s} {m.sum():3d} cells, {(m & (D.k > 0)).sum()} with adds")
say(f"   fewest losers since Jul 2025 in any cell with 16 Dec ok: {D[D.ok16].jul.min():.0f}")
M = A[A.sl <= 60].merge(base[["tp", "sl", "los", "units", "tl", "tu"]], on=["tp", "sl"], suffixes=("", "0"))
assert (M.los <= M.los0 + 1e-9).all() and (M.tl <= M.tl0 + 2).all(), "adds cannot create losers at the same stop"
say(f"\n## adds against no adds, same target and stop (stop <= 60): fewer losers in {np.mean(M.los<M.los0):.0%} of {len(M)} cells, median {np.median(M.los-M.los0):+.0f}; more points per first unit: bars {np.mean(M.units>M.units0):.0%}, ticks {np.mean(M.tu>M.tu0):.0%}; profitable: bars {np.mean(M.units>0):.0%}, ticks {np.mean(M.tu>0):.0%}")
rng = np.random.default_rng(1); q95 = np.quantile([abs(np.corrcoef(rng.permutation(y), y)[0, 1]) for _ in range(3000)], .95)
say(f"\n## November calendar, 15 days, correlation with his day P&L: no adds best {base['corr'].max():+.2f}; adds best {A['corr'].max():+.2f}, median {A['corr'].median():+.2f}; adds that fit 16 Dec best {O['corr'].max():+.2f} (chance for ONE cell: {q95:.2f} at 5 %)")
say(f"\n## his {len(his)} matched trades: how many would add (+3, stop 60, 1-minute bars): " + "; ".join(f"X {x}: {int(A[(A.X==x)&(A.k==1)&(A.tp==3)&(A.sl==60)].hisadd.iloc[0])}" for x in XS))
with open(os.path.join(H, "adds_model.md"), "w") as fo: fo.write("\n".join(OUT) + "\n")
