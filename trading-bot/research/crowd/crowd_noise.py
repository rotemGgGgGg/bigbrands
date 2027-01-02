"""Round S11 - is the hold trade better after loud days? (rules in RESULTS.md)  python crowd/crowd_noise.py <nq_old.pkl> <nq.pkl> <folder with Yahoo json>"""
import sys, os, json, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F; OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def yh(t):
    r = json.load(open(os.path.join(sys.argv[3], t + ".json")))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    return pd.DataFrame({k: q[k] for k in ("high", "low", "close", "volume")}, pd.to_datetime(np.array(r["timestamp"]), unit="s").normalize(), dtype=float)
S = sorted({str(s["d"])[:10]: s for f in sys.argv[1:3] for s in F.sessions(f) if s["d"].year <= 2024}.items()); D = pd.DatetimeIndex([k for k, _ in S]); S = [s for _, s in S]
O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); mv = np.abs(C - O[:, 930:931]); T = []
for d in range(14, len(D)):
    u = mv[d - 14:d].mean(0); A = rg[d - 14:d].mean()
    for q in range(944, 1260, 5):
        z = C[d, q] - O[d, 930]
        if abs(z) > u[q]: s = 1 if z > 0 else -1; R = .1 * A; x = (L[d, q + 1:1316].min() - C[d, q]) if s > 0 else (C[d, q] - H[d, q + 1:1316].max()); g = -1 if x <= -R else (C[d, 1315] - C[d, q]) * s / R; T.append((D[d], g - 1 / R, A, g)); break
T = pd.DataFrame(T, columns=["d", "r", "A", "gross"]).set_index("d"); Q, a, b = yh("QQQ"), yh("TQQQ"), yh("SQQQ"); rel = lambda v: (v / v.shift(1).rolling(60).mean()).shift(1)
T["loud"] = rel(a.close * a.volume + b.close * b.volume).reindex(T.index); T["rng"] = rel((Q.high - Q.low) / Q.close).reindex(T.index); T = T[T.index >= "2011-01-01"].dropna(); y = T.index.year
say(f"{len(T)} hold trades {T.index[0].date()} .. {T.index[-1].date()} | mean {T.r.mean():+.2f} R"); ok = True
for p, q in ((2011, 2014), (2015, 2020), (2021, 2024)):
    t = T[(y >= p) & (y <= q)]; k = t.loud.rank(pct=True); hi, lo = t.r[k > .8], t.r[k <= .2]; ok &= hi.mean() > lo.mean(); say(f"  {p}-{q}: " + " ".join(f"{t.r[(k > i / 5) & (k <= (i + 1) / 5)].mean():+.2f}" for i in range(5)) + f"  (quiet .. loud, R) | loudest minus quietest {hi.mean() - lo.mean():+.2f} R | loudest third {t.r[k > 2 / 3].mean():+.2f} R, wins {100 * (t.r[k > 2 / 3] > 0).mean():.0f}%, all {t.r.mean():+.2f} R")
rk = lambda v: pd.Series(v).rank().values - (len(v) + 1) / 2
def part(x, r, Z): X = np.column_stack(Z); g = lambda v: v - X @ np.linalg.lstsq(X, v, rcond=None)[0]; return np.corrcoef(g(x), g(r))[0, 1]
r, x, Z = rk(T.r), rk(T.loud), [rk(T.rng), rk(T.A)]; n = len(T); sh = range(60, n - 60)
c = [np.corrcoef(x, r)[0, 1], part(x, r, Z)]; N = np.array([[np.corrcoef(np.roll(x, j), r)[0, 1], part(np.roll(x, j), r, Z)] for j in sh]); pv = (N >= c).mean(0)
say(f"(a) {'PASS' if ok else 'FAIL'}\n(b) correlation {c[0]:+.3f}, 95th {np.percentile(N[:, 0], 95):+.3f}, p {pv[0]:.3f} {'PASS' if pv[0] < .05 else 'FAIL'}\n(c) without volatility {c[1]:+.3f}, 95th {np.percentile(N[:, 1], 95):+.3f}, p {pv[1]:.3f} {'PASS' if pv[1] < .05 else 'FAIL'}\n    yesterday's range alone {np.corrcoef(rk(T.rng), r)[0, 1]:+.3f}, 14-day range alone {np.corrcoef(rk(T.A), r)[0, 1]:+.3f}, LOUD with range {np.corrcoef(x, Z[0])[0, 1]:+.2f}")
open(os.path.join(H_, "crowd_noise_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
