"""Round S9 - small traders in the CFTC report (rules in RESULTS.md).  python crowd/cot_s.py <nq_old.pkl> <nq.pkl> <cot.json>"""
import sys, os, json, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, "..", "prop")); import ftmo_lab as F; OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
S = [s for f in sys.argv[1:3] for s in F.sessions(f) if s["d"].year <= 2024]; S = sorted({s["d"]: s for s in S}.values(), key=lambda s: s["d"]); D = pd.DatetimeIndex([s["d"] for s in S]); n = len(S)
O, H, L, C = (1e4 * np.log(np.array([s[k] for s in S])) for k in "ohlc"); rg = H.max(1) - L.min(1); A = np.array([np.nan if i < 14 else rg[i - 14:i].mean() for i in range(n)]); mv = np.abs(C - O[:, 930:931])
T = []                                                            # the hold trade
for d in range(14, n):
    u = mv[d - 14:d].mean(0)
    for q in range(944, 1260, 5):
        z = C[d, q] - O[d, 930]
        if abs(z) > u[q]:
            s = 1 if z > 0 else -1; R = .1 * A[d]; x = (L[d, q + 1:1316].min() - C[d, q]) if s > 0 else (C[d, q] - H[d, q + 1:1316].max()); T.append((D[d], s, (-1 if x <= -R else (C[d, 1315] - C[d, q]) * s / R) - 1 / R)); break
T = pd.DataFrame(T, columns=["d", "s", "r"])
c = pd.DataFrame(json.load(open(sys.argv[3]))); c["t"] = pd.to_datetime(c.report_date_as_yyyy_mm_dd); c = c.sort_values("t").drop_duplicates("t").set_index("t"); lo, sh = (c[f"nonrept_positions_{k}_all"].astype(float) for k in ("long", "short"))
M = pd.DataFrame({"LEAN": (lo - sh) / (lo + sh)}); M["CHANGE"] = M.LEAN.diff(); M = M.rolling(52, min_periods=40).rank(pct=True); M.index = (M.index + pd.Timedelta(days=3)).to_period("W-SUN").start_time + pd.Timedelta(days=7); M = M[~M.index.duplicated(keep="last")]      # the Monday after publication
late = ((M.index >= "2013-10-01") & (M.index < "2013-11-15")) | ((M.index >= "2018-12-24") & (M.index < "2019-03-18")) | ((M.index >= "2023-02-01") & (M.index < "2023-04-01")); M[late] = np.nan
say(f"{len(c)} reports {c.index[0].date()} .. {c.index[-1].date()} | small traders hold {100 * (lo + sh).sum() / (2 * c.open_interest_all.astype(float)).sum():.0f}% of the open positions | average lean {(lo - sh).sum() / (lo + sh).sum():+.2f} | {n} sessions, {len(T)} hold trades")
wk = D.to_period("W-SUN").start_time; W = pd.DataFrame({"w": wk, "o": O[:, 930], "c": C[:, 1319]}).groupby("w").agg(o=("o", "first"), c=("c", "last")); W["ret"] = (W.c - W.o) / 100; M = M.reindex(W.index); T["w"] = T.d.dt.to_period("W-SUN").dt.start_time; iw = W.index.get_indexer(T.w)
def gap(m, kind, lo_, hi_):
    """top fifth minus bottom fifth and its t"""
    if kind == "A": v, x, y = W.ret.values, m, W.index.year
    else: v = T.r.values; x = m[iw]; x = np.where(T.s.values > 0, 1 - x, x); y = T.w.dt.year.values          # high = S is against the trade
    k = (y >= lo_) & (y <= hi_) & np.isfinite(x); a, b = v[k & (x >= .8)], v[k & (x <= .2)]
    return (a.mean() - b.mean(), (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b)), a.mean(), len(a), b.mean(), len(b), v[k].mean()) if min(len(a), len(b)) > 9 else (np.nan,) * 7
for kind, t, u in (("A", "NEXT WEEK, %: S most long minus S most short", "%"), ("B", "HOLD TRADE, R: S most against minus S most with", " R")):
    say(f"\n{t}"); g = {}
    for k in M: g[k] = [gap(M[k].values, kind, *p) for p in ((2011, 2018), (2019, 2024))]; say(f"  {k:7}" + " | ".join(f"{p}: {x[2]:+.2f}{u} ({x[3]}) vs {x[4]:+.2f}{u} ({x[5]}), gap {x[0]:+.2f}, t {x[1]:+.2f}, all {x[6]:+.2f}" for p, x in zip(("2011-18", "2019-24"), g[k])))
    k = max(g, key=lambda k: abs(g[k][0][1])); sg = np.sign(g[k][0][1]); z = np.array([sg * gap(np.roll(M[k].values, j), kind, 2019, 2024)[1] for j in range(26, len(M) - 26)]); z = z[np.isfinite(z)]; me = sg * g[k][1][1]
    say(f"  CHOSEN {k}, sign {'+' if sg > 0 else '-'} | judge t {me:+.2f}, control 95th {np.percentile(z, 95):+.2f}, p {np.mean(z >= me):.3f} -> {'PASS' if me > np.percentile(z, 95) else 'FAIL'}")
open(os.path.join(H_, "cot_s_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
