"""EXITS and the v2 FILTER of the two range bots, against his published numbers.
v1: 1,777 trades, 22 losers, ~$146k.  v2: 762 trades, 0 losers, ~$143k -> $188 a win; same size in v1 -> net profit = 778 wins.
 1 which target / stop gives ~22 losers AND net ~778 average wins (dimensionless, so free of contract size)
 2 November day P&L: is it a fixed target, or does it grow with the range / volatility / the entry bar?
 3 which sub-group of the trades has ~762 trades and no loser - next to the same search on shuffled losers
 4 16 Dec minute by minute
    python botnq/exit_fit.py -> botnq/exit_fit.md"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "dfr"))
import mimic_factory as MF; from dfr_zones import DATA; OUT = []
def say(s=""): print(s, flush=True); OUT.append(s)
z = np.load(DATA + "databento/NQ.npz"); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
X = pd.DataFrame({k: z[k].astype(float) for k in "ohlcv"}, index=t); X = X[X.index >= "2023-09-01"]; Y = MF.load(); X = pd.concat([X, Y[Y.index > X.index[-1]]]); X = X[~X.index.duplicated()].sort_index()
o, h, l, c = (X[k].values for k in "ohlc"); ix = X.index; ses = (ix + pd.Timedelta("6h")).normalize(); m = np.asarray(((ix - ses).total_seconds() // 60).astype(int)); sv = ses.values
b0 = np.flatnonzero(np.r_[True, sv[1:] != sv[:-1]]); b1 = np.r_[b0[1:], len(sv)]
M = {k: MF.tf_map(X, r) for k, r in (("mss5m", "5min"), ("mss15m", "15min"), ("mss1h", "1h"), ("mss4h", "4h"))}
rows, F, G, L, FR, GR = [], [], [], [], [], []; hist = []
for a, b in zip(b0, b1):
    d = pd.Timestamp(sv[a]); mm = m[a:b]
    if b - a < 600 or d.weekday() >= 5: continue
    hh, ll, cc, oo = h[a:b], l[a:b], c[a:b], o[a:b]; dr = hh.max() - ll.min()
    if len(hist) >= 6 and d >= pd.Timestamp("2023-10-16"):
        dd = []
        for bot, ra, rb, e in ((1, 0, 360, 600), (2, 540, 605, 780)):
            r = (mm >= ra) & (mm < rb); w = np.flatnonzero((mm >= rb) & (mm < e))
            if not r.any(): continue
            hi, lo = hh[r].max(), ll[r].min()
            for s, hit, lv in ((1, hh[w] > hi, hi), (-1, ll[w] < lo, lo)):
                if not hit.any(): continue
                k = w[hit.argmax()]; px = max(lv + .25, oo[k]) if s == 1 else min(lv - .25, oo[k]); en = np.searchsorted(mm, 960)
                f, g = (hh[k:en] - px, px - ll[k:en]) if s == 1 else (px - ll[k:en], hh[k:en] - px); g = g.copy(); g[0] = max(0, (px - cc[k]) * s)
                if len(f) < 5: continue
                p = hist[-1]; g30 = np.searchsorted(mm, 570); rec = dict(d=d, bot=bot, m=int(mm[k]), s=s, px=px, rng=hi - lo, adr=np.mean([q[0] for q in hist[-5:]]), atr1=np.mean(hh[k-60:k] - ll[k-60:k]), bar=f[0], last=(cc[en-1] - px) * s,
                    day=(px - oo[0]) * s > 0, yclose=(px - p[1]) * s > 0, yday=(p[1] - p[2]) * s > 0, week=(px - hist[-5][1]) * s > 0, o930=(px - oo[min(g30, k)]) * s > 0 if k > g30 else False, yhilo=(px > p[3]) if s == 1 else (px < p[4]), **{q: v[a+k-1] == s for q, v in M.items()})
                dd.append((rec, np.maximum.accumulate(f), np.maximum.accumulate(g), f, g))
        dd.sort(key=lambda q: q[0]["m"])
        for i, (rec, f, g, fr, gr) in enumerate(dd): rec.update(nth=i, nday=len(dd), sameprev=i > 0 and dd[i-1][0]["s"] == rec["s"], nbot=sum(q[0]["bot"] == rec["bot"] for q in dd[:i])); rows.append(rec); F.append(f); G.append(g); FR.append(fr); GR.append(gr)
    hist.append((dr, cc[-1], oo[0], hh.max(), ll.min()))
T = pd.DataFrame(rows); n = len(T); q = T.px.values / 27000; W = T.d >= pd.Timestamp("2023-10-23")
def run(tp, sl):
    r = np.empty(n)
    for i in range(n):
        a, b = np.searchsorted(F[i], tp[i]), np.searchsorted(G[i], sl[i]); r[i] = tp[i] if a < b else -sl[i] if b < len(G[i]) else T["last"].values[i]
    return r
say(f"trades {T.d.min().date()} -> {T.d.max().date()}: {n} (1,777 in his v1)")
say("\n## 1 - exits: want 22 losers and net = 778 average wins (1,777-trade scale)")
one = np.ones(n); res = []
TPs = [(f"+{x} pts fixed", x * one) for x in (3, 4, 5, 6, 8, 10, 12, 15, 20)] + [(f"+{x} scaled", x * q) for x in (3, 4, 5, 6, 8, 10, 12, 15, 20)] + [(f"+{x:.0%} of range", x * T.rng.values) for x in (.02, .03, .05, .07, .1, .15)] + [(f"+{x:.1%} of 5d range", x * T.adr.values) for x in (.01, .015, .02, .03)]
for tn, tp in TPs:
    for sn, sl in [(f"stop {k}x target", k * tp) for k in (10, 15, 20, 25, 30, 35, 40, 44, 50, 60, 80)] + [("stop = other side of range", T.rng.values + .5), ("stop = 2 ranges", 2 * T.rng.values), ("no stop, out 16:00", 1e9 * one)] + [(f"stop {x} scaled", x * q) for x in (100, 150, 200, 250, 300, 400)]:
        r = run(tp, sl); los = (r <= 0).sum(); aw = r[r > 0].mean(); net = r.sum() / aw; rl = r[T.d == pd.Timestamp("2026-12-16")]; lv = r[(T.d >= pd.Timestamp("2026-11-12")) & (T.d <= pd.Timestamp("2026-12-15"))]
        res.append((abs(np.log(max(los, 1) / 22)) + abs(net * 1777 / n - 778) / 778, tn, sn, los, net * 1777 / n, -r[r <= 0].mean() / aw if los else 0, (lv <= 0).sum(), (rl <= 0).sum(), aw, r))
res.sort(key=lambda x: x[0])
say("   target | stop | losers | net in wins | avg loser in wins | losers 12.11-15.12 | losers 16.12 | contracts NQ for $188 a win")
for x in res[:14]: say(f"   {x[1]:18s} | {x[2]:26s} | {x[3]:3d} | {x[4]:5.0f} | {x[5]:5.1f} | {x[6]} | {x[7]} | {188/20/x[8]:.2f}")
say("   the pairs you named:")
for tn, sn in (("+5 pts fixed", "stop 44x target"), ("+5 scaled", "stop 44x target"), ("+10 pts fixed", "stop 44x target"), ("+10 scaled", "stop 44x target"), ("+5 scaled", "stop 80x target")):
    x = next(r for r in res if r[1] == tn and r[2] == sn); say(f"   {x[1]:18s} | {x[2]:26s} | {x[3]:3d} | {x[4]:5.0f} | {x[5]:5.1f} | {x[6]} | {x[7]} | {188/20/x[8]:.2f}")
say(f"   any of the {len(res)} exits that loses on 16.12: {sum(x[7]>0 for x in res)}; and has no loser 12.11-15.12: {sum(x[7]>0 and x[6]==0 for x in res)}")
say("\n## 2 - what drives his day P&L? (calendar, 150K account, 2-20 Nov; 23 Nov left out)")
P = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640}
N = T[T.d.isin([pd.Timestamp(2026, 11, k) for k in P])]; y = np.array(list(P.values()))
from scipy.stats import spearmanr
for nm, v in (("number of trades", np.ones(len(N))), ("range size", N.rng), ("5-day range", N.adr), ("1m bar size before", N.atr1), ("run past the level in the entry minute", N.bar)):
    s = pd.Series(np.asarray(v, float), index=N.d).groupby(level=0).sum().values; rh, p = spearmanr(s, y); say(f"   {nm:40s} rank corr {rh:+.2f} (p {p:.3f})   $ per unit: median {np.median(y/s):.1f}, spread x{np.percentile(y/s,90)/np.percentile(y/s,10):.1f}")
say("\n## 3 - sub-groups with ~762 trades and no loser"); lit = {}
for k in ("day", "yclose", "yday", "week", "o930", "yhilo", "mss5m", "mss15m", "mss1h", "mss4h", "sameprev"): lit[k] = T[k].values.astype(bool); lit["not " + k] = ~lit[k]
lit.update({"bot 1": T.bot.values == 1, "bot 2": T.bot.values == 2, "long": T.s.values == 1, "short": T.s.values == -1, "first of day": T.nth.values == 0, "first of its bot": T.nbot.values == 0, "days with <= 2": T.nday.values <= 2, "days with 1": T.nday.values == 1})
for k in range(5): lit[f"not {'Mon Tue Wed Thu Fri'.split()[k]}"] = T.d.dt.weekday.values != k
for nm, v in (("range/5d", T.rng / T.adr), ("range/price", T.rng / T.px), ("5d range/price", T.adr / T.px), ("1m bars/price", T.atr1 / T.px), ("minute in window", T.m - np.where(T.bot == 1, 360, 605))):
    for u in (.2, .35, .5, .65, .8): th = np.quantile(v, u); lit[f"{nm} <= q{u:.0%}"] = (v <= th).values; lit[f"{nm} > q{u:.0%}"] = (v > th).values
nm = list(lit); A = np.stack([lit[k] for k in nm]).astype(np.float32); C = [(i, j, k) for i in range(len(nm)) for j in range(i, len(nm)) for k in range(j, len(nm))]; C = np.array(C); rng = np.random.default_rng(1)
Q = np.concatenate([(A[C[a:a+4000, 0]] * A[C[a:a+4000, 1]] * A[C[a:a+4000, 2]]) for a in range(0, len(C), 4000)]) if len(C) * n * 4 < 6e9 else None
cnt = Q.sum(1); keep = (cnt >= 690 * n / 1777) & (cnt <= 835 * n / 1777); C2, Q = C[keep], Q[keep]; simple = C2[:, 1] == C2[:, 2]
say(f"   {len(nm)} conditions, {keep.sum():,} combinations of up to 3 keep the right number of trades")
seen = 0
for x in [r for r in res if 12 <= r[3] <= 35][:4]:
    bad = (x[9] <= 0).astype(np.float32); lz = Q @ bad; pb = np.stack([rng.permutation(bad) for _ in range(100)], 1); lp = Q @ pb
    say(f"\n   exit {x[1]} / {x[2]} ({x[3]} losers): fewest losers with <= 2 conditions {lz[simple].min():.0f} (shuffled {np.median(lp[simple].min(0)):.0f}), with 3: {lz.min():.0f} (shuffled {np.median(lp.min(0)):.0f}); combos with 0: {(lz==0).sum()} (shuffled mean {np.mean((lp==0).sum(0)):.1f}, as many in {np.mean((lp==0).sum(0)>=max((lz==0).sum(),1)):.0%})")
    for j in np.lexsort((np.abs(Q.sum(1) - 762), lz))[:5]: say(f"      {lz[j]:.0f} losers, {Q[j].sum():.0f} trades: " + " + ".join(dict.fromkeys(nm[k] for k in C2[j])))
    say("      yours: " + " | ".join(f"{k}: {A[nm.index(k)].sum():.0f} trades, {(A[nm.index(k)]*bad).sum():.0f} losers" for k in ("bot 1", "bot 2", "first of day", "mss1h", "days with <= 2")))
x = res[0]; k = (x[9] <= 0) & (T.d >= pd.Timestamp("2026-11-02")).values
say(f"\n   losers of the best exit ({x[1]} / {x[2]}) since 2 Nov: " + "; ".join(f"{r.d:%d.%m} bot {r.bot} {r.m//60:02d}:{r.m%60:02d} {'long' if r.s>0 else 'short'} {r.px:.0f}, best run {F[i][-1]:.1f}" for i, r in T[k].iterrows()))
from scipy.stats import binom
say("   1H structure agrees, chance of so few losers: " + "; ".join(f"{x[1]} / {x[2]}: {int(((x[9]<=0)&lit['mss1h']).sum())} of {x[3]}, p {binom.cdf(((x[9]<=0)&lit['mss1h']).sum(), x[3], lit['mss1h'].mean()):.4f}" for x in res[:6]))
say("\n## 4 - 16 Dec 2026"); w = T[T.d == pd.Timestamp("2026-12-16")]
for i, r in w.iterrows(): say(f"   bot {r.bot} {r.m//60:02d}:{r.m%60:02d} {'long' if r.s>0 else 'short'} {r.px:.2f} | best run {F[i][-1]:.0f} pts, worst against {G[i][-1]:.0f} pts by 16:00; before +5 / +20 / +40: " + " / ".join(f"{G[i][min(np.searchsorted(F[i], k), len(G[i])-1)]:.0f}{'' if F[i][-1]>=k else ' (never)'}" for k in (5, 20, 40)))
zz = X[(X.index >= "2026-12-16 06:00") & (X.index < "2026-12-16 12:00")].resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}); say("   15m H/L: " + "  ".join(f"{k:%H:%M} {r.h:.0f}/{r.l:.0f}" for k, r in zz.iterrows()))
open(os.path.join(H, "exit_fit.md"), "w").write("\n".join(OUT) + "\n")
