"""What set the 16 Dec 2026 loser apart from the 24 winners he showed, and does that difference drop losers in 38 months?
Both entries, touch fill, +3 / -60 (fixed before), stop first inside a bar. A cut is taken ONLY from his own 25 trades, then judged on the trades outside 12 Nov - 16 Dec.   python his_loser.py"""
import os, numpy as np, pandas as pd
P = [np.load(os.path.expanduser(f"~/edge-data/databento/{f}.npz")) for f in ("NQ", "NQ_forward")]; c0 = P[0]["t"][-1]
A = {k: np.r_[P[0][k], P[1][k][P[1]["t"] > c0]] for k in "tohlcv"}; ix = pd.to_datetime(A["t"].astype("int64") * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); B = pd.DataFrame({k: A[k] for k in "ohlcv"}, index=ix)["2023-09-15":]; B = B[~B.index.duplicated()]
o, h, l, c, v = (B[k].values for k in "ohlcv"); T = B.index.values; at = lambda x: int(np.searchsorted(T, np.datetime64(x)))
D = [d for d in pd.date_range("2023-10-24", B.index[-1].normalize(), freq="B")]; sess = {}
for d in D:
    a, z = at(d - pd.Timedelta(hours=6 if d.weekday() else 54)), at(d + pd.Timedelta(hours=17))
    if z - a > 600: sess[d] = (h[a:z].max() - l[a:z].min(), c[z - 1], h[a:z].max(), l[a:z].min())
K = list(sess); R = []
for n, d in enumerate(K):
    if n < 6: continue
    adr = np.mean([sess[q][0] for q in K[n - 5:n]]); pc, ph, pl = sess[K[n - 1]][1:]; day0 = at(d - pd.Timedelta(hours=6))
    for bot, (x, y, u) in enumerate(((0, 360, 600), (540, 605, 780)), 1):
        i, j, k = (at(d + pd.Timedelta(minutes=q)) for q in (x, y, u))
        if j - i < 40 or k - j < 60: continue
        H, L = h[i:j].max(), l[i:j].min()
        for s, lv in ((1, H), (-1, L)):
            w = (h[j:k] >= lv) if s > 0 else (l[j:k] <= lv)
            if not w.any(): continue
            e = j + int(w.argmax()); z = at(d + pd.Timedelta(hours=16)); r = np.nan
            for q in range(e, z):
                if q > e and ((l[q] <= lv - 60) if s > 0 else (h[q] >= lv + 60)): r = -60; break
                if (h[q] >= lv + 3.25) if s > 0 else (l[q] <= lv - 3.25): r = 3; break
            if np.isnan(r): r = (c[z - 1] - lv) * s
            back = lambda m: (lv - c[max(e - 1 - m, 0)]) * s; ext = i + int((h[i:j].argmax()) if s > 0 else l[i:j].argmin()); wd = H - L; hr = B.iloc[max(e - 1440, 0):e]; g = hr.c.resample("60min").last().dropna().values
            f = dict(minutes_after_range=(T[e] - T[j]).astype("timedelta64[m]").astype(int), age_of_level=(T[e] - T[ext]).astype("timedelta64[m]").astype(int), width=wd / adr, adr=adr / lv, run_5m=back(5) / adr, run_15m=back(15) / adr, run_30m=back(30) / adr, run_60m=back(60) / adr, from_day_open=(lv - o[day0]) * s / adr, from_prev_close=(lv - pc) * s / adr, beyond_prev_day=((lv - ph) if s > 0 else (pl - lv)) / adr, trend_24h=(g[-1] - g[0]) * s / adr, trend_6h=(g[-1] - g[-7 if len(g) > 6 else 0]) * s / adr, over_mean=(c[e - 1] - hr.c.mean()) * s / adr, vol_5m=v[e - 5:e].mean() / max(v[max(e - 60, 0):e].mean(), 1), bar_range=(h[e - 5:e] - l[e - 5:e]).mean() / adr, open_gap=(o[e] - c[e - 1]) * s / adr, dist_before=(lv - c[e - 1]) * s / adr, day_range_used=(h[day0:e].max() - l[day0:e].min()) / adr, side=s, bot=bot, weekday=d.weekday())
            R.append(dict(day=d, minute=T[e], pts=r, **f))
R = pd.DataFrame(R); X = [q for q in R.columns if q not in ("day", "minute", "pts", "side", "bot", "weekday")]; R["lose"] = R.pts < -20
W = R[(R.day >= "2026-11-12") & (R.day <= "2026-12-16")]; ch = pd.read_csv("trades_exact.csv"); his = W[W.day.isin(pd.to_datetime(ch.date.unique())) & ~((W.day == "2026-11-16") & (W.bot == 2))]; L16 = W[(W.day == "2026-12-16")]; print("16 Dec:\n", L16[["minute", "side", "bot", "pts", "minutes_after_range", "age_of_level", "width"]].to_string()); lo = L16[(L16.bot == 1) & (L16.side == -1)].iloc[0]; print("rebuilt trades on his charted days", len(his), "losers among them on bars", int(his.lose.sum())); his = pd.concat([his, L16[L16.index != lo.name]])
O = R[(R.day < "2026-11-12")]; hv = O.day >= "2025-07-25"; n, m = len(O), int(O.lose.sum()); print(f"outside: {n} trades, {m} losers ({m/n:.1%}), since 25 Jul 2025 {int(O.lose[hv].sum())}"); from math import comb
rg = np.random.default_rng(1); print("feature | loser | his winners low..high | rank of the loser among them | cut from HIS trades: trades dropped, losers dropped, chance p"); out = []
for q in X:
    a = his[q].values; z = lo[q]; out_ = z > a.max() or z < a.min(); rk = np.mean(a < z); txt = "inside the winners"
    if out_:
        cut = (z + (a.max() if z > a.max() else a.min())) / 2; dr = (O[q] > cut) if z > a.max() else (O[q] < cut); nd, ld = int(dr.sum()), int(O.lose[dr].sum()); pv = sum(comb(m, i) * comb(n - m, nd - i) for i in range(ld, min(m, nd) + 1)) / comb(n, nd); txt = f"OUTSIDE cut {cut:.3g}: drops {nd} trades ({nd/n:.0%}), {ld} of {m} losers ({ld/m:.0%}), p {pv:.2f}, leaves since Jul 2025 {int(O.lose[hv & ~dr].sum())}"
    print(f"  {q:20s} {z:8.3f} | {a.min():8.3f}..{a.max():8.3f} | {rk:4.0%} | {txt}")
# history first: one-sided cuts that leave 43 % of the trades (his 762 of 1,777), chosen on the first half, judged on the second; shuffled losers = luck
def scan(y, part): return [(int(y[part & k].sum()), nm) for nm, k in CUTS]
CUTS = [((q, sd), (O[q] <= O[q].quantile(.43)).values if sd < 0 else (O[q] >= O[q].quantile(.57)).values) for q in X for sd in (-1, 1)]; y = O.lose.values; full = np.ones(n, bool); best = min(scan(y, full)); pl = [min(scan(rg.permutation(y), full))[0] for _ in range(1000)]; print(f"\nbest single cut leaving 43 % of trades: {best[1]} leaves {best[0]} of {m} losers; shuffled losers do as well {np.mean(np.array(pl) <= best[0]):.0%} (median {np.median(pl):.0f})")
half = (O.day < O.day.iloc[n // 2]).values; a = min(scan(y, half)); k = dict(CUTS)[a[1]]; print("chosen on the first half:", a[1], f"{a[0]} of {int(y[half].sum())} | second half {int(y[~half & k].sum())} of {int(y[~half].sum())}, expected by luck {y[~half].sum()*k[~half].mean():.1f}")
C2 = [k1 & k2 for i, (_, k1) in enumerate([(None, (O[q] <= O[q].quantile(z)).values if sd < 0 else (O[q] >= O[q].quantile(1 - z)).values) for q in X for sd in (-1, 1) for z in (.55, .65, .8)]) for k2 in [w[1] for w in CUTS]]; C2 = np.array([w for w in C2 if .38 <= w.mean() <= .48]) if any(.38 <= w.mean() <= .48 for w in C2) else np.array([w for w in C2 if w.mean() > .25]); f = C2.astype(np.float32); b2 = (f @ y.astype(np.float32)).min(); p2 = [(f @ rg.permutation(y).astype(np.float32)).min() for _ in range(500)]; print(f"pairs of cuts, {len(C2)}, keeping {C2.mean():.0%}: fewest losers {b2:.0f}, shuffled as good {np.mean(np.array(p2) <= b2):.0%} (median {np.median(p2):.0f})")
p_live = .43; print(f"\nif the live bot kept only 43 % of the signals, 24 or more taken of 25 has a chance of {sum(comb(25,i)*p_live**i*(1-p_live)**(25-i) for i in (24,25)):.0e}")
