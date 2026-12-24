"""Does an exit by the candle explain HIS days? On ticks: his signals 2 Nov - 2 Dec, each exit rule's points a day against his dollars with ONE size per account; how many of his 24 charted trades win; what 23 Nov gives.
Placebo: the same scan on shuffled dollars.   python his_candle.py"""
import os, glob, numpy as np, pandas as pd
EV = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 18: 394, 19: 196, 20: 640, 24: 292.5, 25: 312.5, 30: 342.5}; CAL = {f"2026-11-{k:02d}": v for k, v in EV.items()}; LIVE = {"2026-11-24": 525.56, "2026-11-25": 290.56, "2026-11-30": 336.30, "2026-12-01": 217.78, "2026-12-02": 267.78}
F = np.load(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ 12-26*.npz"))[0]); t, p = F["t"], F["p"].astype(float); ns = lambda d, m: (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").value; H = pd.read_csv("trades_exact.csv"); CH = set(H.date); G = []
for d in sorted(set(CAL) | set(LIVE) | {"2026-11-23"}):
    for bot, (x, y, u) in enumerate(((0, 360, 600), (540, 605, 780))):
        i, j, k = (int(np.searchsorted(t, ns(d, q))) for q in (x, y, u))
        for s, lv in ((1, p[i:j].max()), (-1, p[i:j].min())):
            w = (p[j:k] - lv) * s >= 0
            if w.any() and not (d == "2026-11-16" and bot): G.append((d, s, j + int(w.argmax()), int(np.searchsorted(t, ns(d, 960))), lv))
def ex(q, dl, tf, kind, b, tg, S):
    d, s, n, e, lv = q; k = max(int(np.searchsorted(t, t[n] + int(dl * 1e9), "right")) - 1, n); e = min(e, int(np.searchsorted(t, t[k] + 3600 * 10**9 * 2))); g = (p[k:e] - p[k]) * s; w = tf * 60 * 10**9; b0 = (t[n] // w + 1) * w; B = np.clip(np.searchsorted(t[k:e], np.arange(b0, t[e - 1], w) + 50_000_000) - 1, 0, len(g) - 1); st = int(np.argmax(g <= -S)) if g.min() <= -S else 10**9; x = B[min(b, len(B) - 1)] if kind == "close" else (B[g[B] >= b + 1][0] if (g[B] >= b + 1).any() else len(g) - 1); tt = int(np.argmax(g >= tg + .25)) if tg and g.max() >= tg + .25 else 10**9
    return (-S if st < min(x, tt) else tg if tt <= x else g[x]) - .95, (min(x, tt, st) <= B[0])
R = [(dl, tf, k, b, tg, S) for dl in (0, .05, .25) for tf in (1, 2, 5) for k, b in (("close", 0), ("close", 1), ("close", 2), ("profit", 0), ("profit", 3), ("profit", 10)) for tg in (0, 10, 15, 20, 30, 40) for S in (60,) if not (k == "profit" and tg and tg <= b)]
V = {r: [ex(q, *r) for q in G] for r in R}; day = np.array([q[0] for q in G]); chd = np.array([q[0] in CH for q in G]); DY = lambda r: pd.Series([v[0] for v in V[r]]).groupby(day).sum(); P = {r: DY(r) for r in R}; rg = np.random.default_rng(6)
print("signals", len(G), "on charted days", chd.sum(), "| his fact: all charted winners, exit inside the entry candle")
for r in [(.05, 2, "close", 0, 0, 60), (.05, 2, "close", 1, 0, 60), (.05, 1, "close", 1, 0, 60), (.05, 2, "profit", 0, 0, 60), (.05, 1, "profit", 10, 0, 60), (.05, 2, "close", 1, 10, 60), (.05, 2, "close", 1, 20, 60), (.05, 1, "profit", 0, 20, 60)]: v = np.array([x[0] for x in V[r]]); q = np.array([x[1] for x in V[r]]); print("  ", r, f"| charted wins {int((v[chd]>0).sum())}/{chd.sum()}, out in the entry candle {q[chd].mean():.0%}, avg {v[chd].mean():+.1f} | 23 Nov {P[r]['2026-11-23']:+.0f} | days in profit {int((P[r]>0).sum())}/{len(P[r])}")
for nm, D in (("calendar", CAL), ("MFFU live", LIVE)):
    ks = list(D); y = np.log(np.array(list(D.values()))); X = np.array([P[r].reindex(ks).values for r in R]); ok = (X > 0).all(1); L = np.log(np.where(X > 0, X, 1)); sc = lambda y: np.where(ok, np.sqrt(((y - L - (y - L).mean(1, keepdims=True))**2).sum(1) / (len(y) - 1)), 9); s = sc(y); pl = np.array([sc(rg.permutation(y)).min() for _ in range(1000)]); print(f"\n{nm}: {len(R)} exits, every day in profit in {ok.sum()}; dollars alone vary x{np.exp(y.std(ddof=1)):.2f}")
    rk = [np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1] for x in X]; b = int(np.argmax(rk)); pr = [max(np.corrcoef(pd.Series(x).rank(), z)[0, 1] for x in X[::3]) for z in [rg.permutation(pd.Series(y).rank().values) for _ in range(60)]]; print(f"   best rank correlation {rk[b]:+.2f} {R[b]}; shuffled dollars reach it {np.mean(np.array(pr) >= rk[b]):.0%}")
    for k in s.argsort()[:4]:
        if s[k] < 9: print("  ", R[k], f"miss x{np.exp(s[k]):.2f}, shuffled as good {np.mean(pl <= s[k]):.0%}, size {np.exp((y-L[k]).mean())/2:.0f} MNQ, points a day", np.round(X[k], 0))
