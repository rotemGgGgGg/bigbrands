"""What size, stop and target can give his dollars? (1) every split into minis + micros that his MFFU cents allow, trades of a day need not have the same size;
(2) which trade-level quantity moves with his dollars: target or size proportional to X^p, placebo = the same scan on shuffled dollars.   python his_risk.py"""
import os, itertools, numpy as np, pandas as pd, glob
D = {"2026-11-23": 3647.78, "2026-11-24": 525.56, "2026-11-25": 290.56, "2026-11-30": 336.30, "2026-12-01": 217.78, "2026-12-02": 267.78, "2026-12-16": -3515.18}
print("(1) minis a + micros b closed in the day, fees 4.68 / 1.90; total in MNQ, average points a contract")
for d, v in D.items():
    o = []
    for a, b in itertools.product(range(0, 31), range(0, 60)):
        g = round(v * 100) + 468 * a + 190 * b; n = 10 * a + b
        if n and g % (500 if b == 0 else 50) == 0: o.append((n, a, b, round(g / 200 / n, 1)))
    o.sort(); print(" ", d, v, "| smallest totals:", o[:6])
# (2)
EV = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640, 24: 292.5, 25: 312.5, 30: 342.5}; U = {f"2026-11-{k:02d}": v for k, v in EV.items()}
F = [np.load(f) for f in sorted(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ 12-26*.npz")))][0]; t, p, vv = F["t"], F["p"], F["v"]; ns = lambda d, m: (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").value
i0, i1 = np.searchsorted(t, [ns("2026-10-25", 0), ns("2026-12-01", 0)]); X = pd.DataFrame(dict(p=p[i0:i1], v=vv[i0:i1]), index=pd.to_datetime(t[i0:i1], utc=True).tz_convert("America/New_York").tz_localize(None)); M = X.p.resample("1min").ohlc().dropna(); M["v"] = X.v.resample("1min").sum()
def atr(z, n): return (z.high - z.low).tail(n).mean()
R = []
for d in U:
    day = pd.Timestamp(d); used = False
    for bot, (x, y, u) in {1: (0, 360, 600), 2: (540, 605, 780)}.items():
        q = M[day + pd.Timedelta(minutes=x):day + pd.Timedelta(minutes=y) - pd.Timedelta("1s")]; hi, lo = q.high.max(), q.low.min(); w = M[day + pd.Timedelta(minutes=y):day + pd.Timedelta(minutes=u) - pd.Timedelta("1s")]
        for s, lv in ((1, hi), (-1, lo)):
            h = w[(w.high >= hi) if s > 0 else (w.low <= lo)]
            if not len(h): continue
            T0 = h.index[0]; B = M[:T0 - pd.Timedelta("1s")]; g = h.iloc[0]; f = dict(d=d, bot=bot, s=s, one=1., width=hi - lo, price=lv)
            for tf in (1, 2, 5, 15, 60): z = B.tail(tf * 40).resample(f"{tf}min").agg(dict(open="first", high="max", low="min", close="last", v="sum")).dropna(); f[f"atr14_{tf}m"] = atr(z, 14); f[f"last_{tf}m"] = (z.high - z.low).iloc[-1]; f[f"stop_{tf}m"] = max((lv - z.low.iloc[-1]) if s > 0 else (z.high.iloc[-1] - lv), .25); f[f"vol_{tf}m"] = float(z.v.iloc[-1])
            z = B[B.index >= day]; f["day_range"] = z.high.max() - z.low.min(); f["from_open"] = abs(lv - z.open.iloc[0]) + 1; f["since"] = (T0 - day).total_seconds() / 60 - y + 1; pv = B[B.index < day].tail(1380); f["prev_day"] = pv.high.max() - pv.low.min(); f["bar_range"] = g.high - g.low; f["bar_past"] = max((g.high - lv) if s > 0 else (lv - g.low), .25)
            for k in (15, 30, 60): e = M[T0:].iloc[:k]; f[f"run_{k}m"] = max((e.high.max() - lv) if s > 0 else (lv - e.low.min()), .25); sw = B.tail(k); f[f"swing_{k}m"] = max((lv - sw.low.min()) if s > 0 else (sw.high.max() - lv), .25)
            j = int(np.searchsorted(t, T0.tz_localize("America/New_York").value)); k = j + int(((p[j:j + 400000] - lv) * s >= 0).argmax())
            for sec in (1, 5, 15, 30, 60): e = int(np.searchsorted(t, t[k] + sec * 10**9)); f[f"best_{sec}s"] = max(((p[k:e] - lv) * s).max(), .25); f[f"vol_{sec}s"] = float(vv[k:e].sum())
            R.append(f)
R = pd.DataFrame(R).fillna(1.); print("\n(2) signals a day", R.groupby("d").size().to_dict()); V = np.log(np.array([U[d] for d in U])); C, N = [], []
for c in [c for c in R if c not in ("d", "bot", "s")]:
    for pw in (-2, -1, -.5, .5, 1, 2):
        for nm, ag in (("sum", "sum"), ("mean", "mean")): z = np.log((R[c] ** pw).groupby(R.d).agg(ag).reindex(list(U)).values); C.append(V * 0 + z); N.append((c, pw, nm))
C = np.array(C); res = lambda y: np.sqrt(((y[None] - C - (y[None] - C).mean(1, keepdims=True)) ** 2).sum(1) / (len(y) - 1)); e = res(V); rg = np.random.default_rng(5); PL = np.array([res(rg.permutation(V)).min() for _ in range(3000)]); print("his dollars alone vary by a factor", round(float(np.exp(V.std(ddof=1))), 2))
for k in e.argsort()[:14]: print("  ", N[k], "miss factor", round(float(np.exp(e[k])), 2), "| shuffled scan as good", f"{np.mean(PL <= e[k] + 1e-12):.1%}")
R.to_csv(os.path.join(os.environ["BT_TMP"], "his_sig.csv"), index=False)
