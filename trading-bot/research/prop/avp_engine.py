"""AVP ENGINE - one table of every AVP pierce-and-reverse signal + features, a filter scoreboard, an Excel export.
SIGNAL (same as avp_pierce.py, generalised): an AVP zone's FIRST touch of the day (from 09:30 NY) falls in the window,
price comes from outside; within 30 min it trades through the whole zone -> limit at the far edge, reversal direction.
Base exit: stop 0.4 S, target 1.5 x stop, 90 min (15:55 at the latest), 0.5 pt cost, fill minute: stop only.
GROUPS (breadth): symbol (NQ, ES if present) x zones (L1 / all) x window (10:00 = 09:45-10:05 | 10-11 | 11-13 | 13-15:30)
  - one trade per group per day (the first).
EXECUTION columns per trade: R_base | R_deep (limit 0.1 S beyond the far edge) | R_t10 / R_t20 (out after 10 / 20 min) |
  R_be (stop to entry after +0.5 R).
FEATURES (all known before the fill minute - checked by avp_engine2.py's look-ahead test): fvg_any / fvg_qt (a live same-direction 1-min FVG overlapping the AVP zone; qt = it
  also passes the QT quarter rule) | trend5 / trend1 (5-day / 1-day move in the trade's direction, in S) | gap (open vs
  yesterday's close, trade direction, S) | run (09:30 open -> entry, trade direction, S) | pierce_bar (range of the minute before the fill, S)
  | approach (15-min move into the touch, S) | open_mu (09:30 open vs ladder centre, trade direction, S) | vol (S / its
  20-day median) | or15 (09:30-09:45 range, S) | dow | d_pdhl (entry to yesterday's RTH high/low, S) | d_onhl (to the
  overnight high/low, S) | d_vwap (to today's VWAP, trade direction, S) | d_round (to the nearest 100, pts) | tmin.
SCOREBOARD on the main group (NQ, L1, 10:00) and on all NQ groups pooled: for each feature, 4 rules from its 2023-24
terciles (keep low third / keep high third / drop low third / drop high third). CHOOSE on 2023-24, JUDGE on 2025-26.
PERMUTATION: the best 2023-24 improvement is compared with the best found when the feature values are shuffled (200 x)
- if shuffled features find as much, the 'best filter' is luck.
    python prop\\avp_engine.py     (~10-30 min)  -> prop\\avp_engine_results.txt + prop\\avp_engine_trades.csv (Excel)
"""
import os, sys, importlib, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from avp10 import zones, J
R0, R16, EXITMAX, COST = J(9, 30), J(16, 0), J(15, 55), 0.5
SETS = {"L1": ["L1+", "L1-"], "all": ["L1+", "L1-", "L2+", "L2-", "L3+", "L3-", "B"]}
WINS = {"10:00": (J(9, 45), J(10, 5)), "10-11": (J(10, 5), J(11, 0)), "11-13": (J(11, 0), J(13, 0)), "13-15:30": (J(13, 0), J(15, 30))}
FEATS = ["fvg_any", "fvg_qt", "trend5", "trend1", "gap", "run", "pierce_bar", "approach", "open_mu", "vol", "or15", "dow", "d_pdhl", "d_onhl", "d_vwap", "d_round", "tmin"]
BIN = ("fvg_any", "fvg_qt")
# QT FVG (pine qt_fvg_1m / dfr/avp_open_qt.py): 1-min 3-bar FVG, bullish low[k] > high[k-2], bearish high[k] < low[k-2];
# live = not inverted (bullish: a close below its bottom) and < 6 h old; QT rule = born in the live quarter or its pair
# (quarter = floor((t - 18:00) / 5.625 min) mod 4 + 1; pairs 1<->3, 2<->4).
QTR = (np.floor(np.arange(1380) / 5.625) % 4 + 1).astype(int); QPI = {1: 3, 2: 4, 3: 1, 4: 2}


def gaps(s):
    h, l, c = s["h"].astype(float), s["l"].astype(float), s["c"].astype(float); out = {}
    for d in (1, -1):
        k = np.flatnonzero(l[2:] > h[:-2]) + 2 if d == 1 else np.flatnonzero(h[2:] < l[:-2]) + 2
        lo = h[k - 2] if d == 1 else h[k]; hi = l[k] if d == 1 else l[k - 2]; inv = np.full(len(k), 10 ** 6)
        for n, (kk, a, b) in enumerate(zip(k, lo, hi)):
            x = np.flatnonzero(c[kk + 1:] < a) if d == 1 else np.flatnonzero(c[kk + 1:] > b)
            if len(x): inv[n] = kk + 1 + int(x[0])
        out[d] = (k, lo, hi, inv)
    return out


def fvg_flags(G, d, zlo, zhi, j):
    """(any, qt): a live same-direction gap born before minute j, < 6 h old, overlapping the zone [zlo, zhi]"""
    k, lo, hi, inv = G[d]; m = (k < j) & (k >= j - 360) & (inv >= j) & (lo <= zhi) & (hi >= zlo)
    if not m.any(): return 0, 0
    q = QTR[min(j, 1379)]; return 1, int(np.isin(QTR[k[m]], (q, QPI[q])).any())


OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def setup(s, Z, names, win):
    h, l, c = s["h"], s["l"], s["c"]; a, b = win; best = None
    for n in names:
        lo, hi = Z[n]
        for m in range(R0, b):
            if h[m] >= lo and l[m] <= hi:
                if m < a or lo <= c[m - 1] <= hi: break
                side = -1 if c[m - 1] < lo else 1; far = hi if side == -1 else lo
                for k in range(m, min(m + 30, EXITMAX)):
                    if (h[k] > far) if side == -1 else (l[k] < far):
                        if best is None or k < best[0]: best = (k, far, side, m, n)
                        break
                break
    return best


def sim(s, k, e, side, sl, tp, end, limit=True, be=False):
    h, l, c = s["h"], s["l"], s["c"]; stp = e - side * sl; moved = False
    for j in range(k, end):
        if (l[j] <= stp) if side == 1 else (h[j] >= stp): return ((stp - e) * side - COST) / sl
        if j > k or not limit:
            if (h[j] >= e + side * tp) if side == 1 else (l[j] <= e + side * tp): return (tp - COST) / sl
            if be and not moved and ((h[j] - e) if side == 1 else (e - l[j])) >= 0.5 * sl: stp = e; moved = True
    return ((c[end - 1] - e) * side - COST) / sl


def features(S, i, Z, Sd, k, far, side, m):
    s, p = S[i], S[i - 1]; h, l, c, o, v = s["h"], s["l"], s["c"], s["o"], s["v"]; o0 = float(o[R0])
    M = (Z["L1+"][0] + Z["L1+"][1]) / 2 - Sd
    c5 = float(S[i - 5]["c"][R16 - 1]) if i >= 5 else np.nan; pc = float(p["c"][R16 - 1]); pc2 = float(S[i - 2]["c"][R16 - 1]) if i >= 2 else np.nan
    tp_ = (h + l + c) / 3; kk = max(k, R0 + 1); vv = v[R0:kk]; vw = float((tp_[R0:kk] * vv).sum() / vv.sum()) if vv.sum() > 0 else float(tp_[R0:kk].mean())
    ph, pl = float(p["h"][R0:R16].max()), float(p["l"][R0:R16].min()); oh, ol = float(h[:R0].max()), float(l[:R0].min())
    return dict(trend5=(o0 - c5) * side / Sd, trend1=(pc - pc2) * side / Sd, gap=(o0 - pc) * side / Sd, run=(far - o0) * side / Sd,
                pierce_bar=float(h[k - 1] - l[k - 1]) / Sd, approach=float(c[m - 1] - c[max(m - 16, 0)]) * -side / Sd, open_mu=(o0 - M) * side / Sd,
                or15=float(h[R0:J(9, 45)].max() - l[R0:J(9, 45)].min()) / Sd, dow=s["d"].weekday(),
                d_pdhl=min(abs(far - ph), abs(far - pl)) / Sd, d_onhl=min(abs(far - oh), abs(far - ol)) / Sd, d_vwap=(vw - far) * side / Sd,
                d_round=min(far % 100, 100 - far % 100), tmin=k - R0)


def build(sym):
    os.environ["EDGE_SYMBOL"] = sym
    import dfr_zones; importlib.reload(dfr_zones)
    S = dfr_zones.load(); N = len(S); Svals = []; rows = []
    for i in range(N):
        Z, Sd = zones(S[i]); Svals.append(Sd)
    Svals = np.array(Svals)
    for i in range(6, N):
        if S[i]["d"].year < 2019: continue
        s = S[i]; Z, Sd = zones(s); G = gaps(s)
        for (zs, names), (wn, win) in itertools.product(SETS.items(), WINS.items()):
            st = setup(s, Z, names, win)
            if not st: continue
            k, far, side, m, zn = st; sl = 0.4 * Sd; tp = 1.5 * sl; end = min(k + 90, EXITMAX)
            r = dict(sym=sym, zones=zs, window=wn, date=s["d"].strftime("%Y-%m-%d"), year=s["d"].year, zone=zn, side="BUY" if side == 1 else "SELL",
                     entry=round(far, 2), S=round(Sd, 1), R_base=sim(s, k, far, side, sl, tp, end), R_t10=sim(s, k, far, side, sl, tp, min(k + 10, EXITMAX)),
                     R_t20=sim(s, k, far, side, sl, tp, min(k + 20, EXITMAX)), R_be=sim(s, k, far, side, sl, tp, end, be=True))
            de = far - side * 0.1 * Sd; kd = None
            for j in range(k, min(k + 30, EXITMAX)):
                if (s["l"][j] <= de) if side == 1 else (s["h"][j] >= de): kd = j; break
            r["R_deep"] = sim(s, kd, de, side, sl, tp, min(kd + 90, EXITMAX)) if kd is not None else np.nan
            f = features(S, i, Z, Sd, k, far, side, m); f["fvg_any"], f["fvg_qt"] = fvg_flags(G, side, Z[zn][0], Z[zn][1], k); f["vol"] = Sd / np.median(Svals[max(i - 20, 0):i]) if i > 0 else np.nan; r.update(f); rows.append(r)
    return pd.DataFrame(rows)


def st(x):
    x = x.dropna()
    if len(x) < 15: return None
    return dict(n=len(x), win=(x > 0).mean(), R=x.mean(), t=x.mean() / (x.std(ddof=1) / np.sqrt(len(x)) + 1e-12))


def cell(d): return f"{d['n']:4d} {d['win']:4.0%} {d['R']:+.2f}R (t{d['t']:+4.1f})" if d else f"{'-':>24}"


def rules(D, feat):
    """4 tercile rules from 2023-24 -> list of (name, mask function); yes / no for the FVG flags"""
    if feat in BIN: return [(f"{feat} = 1", lambda x: x == 1), (f"{feat} = 0", lambda x: x == 0)]
    q = D.loc[D.year.between(2023, 2024), feat].dropna().quantile([1 / 3, 2 / 3]).values
    return [(f"{feat} <= {q[0]:.2f}", lambda x: x <= q[0]), (f"{feat} >= {q[1]:.2f}", lambda x: x >= q[1]),
            (f"{feat} > {q[0]:.2f}", lambda x: x > q[0]), (f"{feat} < {q[1]:.2f}", lambda x: x < q[1])]


def board(D, title, rng):
    IS, OOS = D[D.year.between(2023, 2024)], D[D.year.between(2025, 2026)]
    b_is, b_oos = st(IS.R_base), st(OOS.R_base)
    say(f"\n== FILTERS on {title}: base 2023-24 {cell(b_is)} | 2025-26 {cell(b_oos)}")
    if not b_is: return
    out = []
    for f in FEATS:
        for name, fn in rules(D, f):
            a, b = st(IS.R_base[fn(IS[f])]), st(OOS.R_base[fn(OOS[f])])
            if a and a["n"] >= 20: out.append((a["R"] - b_is["R"], name, a, b))
    out.sort(key=lambda x: -x[0])
    if not out: say("   too few trades for tercile filters (need >= 20 kept on 2023-24)"); return
    for d, name, a, b in out[:12]:
        say(f"   {name:24} 2023-24 {cell(a)} ({d:+.2f}) | 2025-26 {cell(b)}  {'BEATS BASE' if b and b_oos and b['R'] > b_oos['R'] else ''}")
    real = out[0][0] if out else 0; null = []
    for _ in range(200):
        P = D.copy(); idx = P.index[P.year.between(2023, 2024)]
        for f in FEATS: P.loc[idx, f] = rng.permutation(P.loc[idx, f].values)
        PI = P.loc[idx]; best = -9
        for f in FEATS:
            for name, fn in rules(P, f):
                a = st(PI.R_base[fn(PI[f])])
                if a and a["n"] >= 20: best = max(best, a["R"] - b_is["R"])
        null.append(best)
    say(f"   PERMUTATION: best real 2023-24 gain {real:+.2f} R vs shuffled features: median {np.median(null):+.2f}, 95th pct {np.percentile(null, 95):+.2f}"
        f" -> {'NOT luck' if real > np.percentile(null, 95) else 'could be luck'}")


if __name__ == "__main__":
    data = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "databento")
    syms = [x for x in ("NQ", "ES", "YM", "RTY") if os.path.exists(os.path.join(data, f"{x}.npz"))]
    say(f"AVP ENGINE. Symbols found: {', '.join(syms)}. Every row: one trade (base exit unless stated). Cells: trades, win, avg R (t).")
    D = pd.concat([build(x) for x in syms], ignore_index=True)
    D.to_csv(os.path.join(H, "avp_engine_trades.csv"), index=False)
    say(f"\n== BREADTH (base exit) - group: 2019-22 | 2023-24 | 2025-26")
    for (sym, zs, wn), g in D.groupby(["sym", "zones", "window"], sort=False):
        say(f"   {sym:3} {zs:3} {wn:8} | {cell(st(g[g.year.between(2019, 2022)].R_base))} | {cell(st(g[g.year.between(2023, 2024)].R_base))} | {cell(st(g[g.year.between(2025, 2026)].R_base))}")
    say(f"\n== EXECUTION (NQ L1 10:00) - 2023-24 | 2025-26")
    M = D[(D.sym == "NQ") & (D.zones == "L1") & (D.window == "10:00")]
    for col in ("R_base", "R_deep", "R_t10", "R_t20", "R_be"):
        say(f"   {col:7} | {cell(st(M[M.year.between(2023, 2024)][col]))} | {cell(st(M[M.year.between(2025, 2026)][col]))}")
    rng = np.random.default_rng(5)
    board(M, "NQ L1 10:00 (main)", rng)
    board(D[(D.sym == "NQ") & (D.zones == "L1")], "NQ L1, all windows pooled", rng)
    say("\n== QT FVG (NQ L1 10:00 and NQ all windows) - 2023-24 | 2025-26")
    for title, G_ in (("L1 10:00", M), ("NQ all", D[D.sym == "NQ"])):
        for col, val in (("fvg_any", 1), ("fvg_any", 0), ("fvg_qt", 1), ("fvg_qt", 0)):
            g = G_[G_[col] == val]
            say(f"   {title:9} {col}={val} | {cell(st(g[g.year.between(2023, 2024)].R_base))} | {cell(st(g[g.year.between(2025, 2026)].R_base))}")
    say("\n== BOOK - equity in R, trades in date order (several windows may trade the same day)")
    for name, sel in (("NQ L1 10:00 (clean)", (D.sym == "NQ") & (D.zones == "L1") & (D.window == "10:00")),
                      ("v1: NQ all 10:00 + all 11-13", (D.sym == "NQ") & (D.zones == "all") & D.window.isin(["10:00", "11-13"]))):
        B = D[sel & (D.year >= 2023)].sort_values(["date", "window"]); r = B.R_base.values
        if len(r) < 10: continue
        eq = np.cumsum(r); dd = (eq - np.maximum.accumulate(eq)).min(); streak = mx = 0
        for x in r: streak = streak + 1 if x < 0 else 0; mx = max(mx, streak)
        yrs = B.groupby("year").R_base.agg(["count", "sum"]); mon = B.assign(m=B.date.str[:7]).groupby("m").R_base.sum()
        say(f"   {name:30} {len(r)} trades, total {eq[-1]:+.1f} R, max drawdown {dd:.1f} R, longest losing streak {mx}, "
            f"worst month {mon.min():+.1f} R, months up {np.mean(mon > 0):.0%}")
        say("      by year: " + "  ".join(f"{y}: {int(c)} tr {v:+.1f} R" for y, (c, v) in yrs.iterrows()))
    say("\nRead: a group adds breadth if it is positive in 2023-24 AND 2025-26. A filter counts only if it beats the base on")
    say("2025-26 AND the permutation says 'NOT luck'. avp_engine_trades.csv has every trade + every feature for Excel.")
    open(os.path.join(H, "avp_engine_results.txt"), "w").write("\n".join(OUT) + "\n")
