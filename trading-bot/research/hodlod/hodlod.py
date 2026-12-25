"""HOD/LOD 'algorithmic levels' indicator (TikTok 'Adx', Sep-Dec 2026) - rebuilt from screenshots and tested.
Run on the PC (Databento NQ / ES):
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research\\hodlod
    python hodlod.py
WHAT THE SCREENSHOTS SHOW (read off 6 NQ charts + 1 ES chart, every level fits to ~2 points):
  every line is  session open (18:00 NY)  +/-  k * sigma, one sigma per day, with
    HOD/LOD p% lines   k = PhiInv((1+p)/2)   (reflection principle: P(max of a random walk > k*sigma) = 2(1-Phi(k)))
                       64% 0.9154 | 58% 0.8064 | 80% 1.2816 | 88% 1.5548
    zone A  up   0.745 .. 0.855  (label ~0.40-0.48)      zone A down 0.560 .. 0.645 (label ~0.52-0.57)
    zone B  both 1.350 .. 1.555  (label ~0.12-0.15)
  So the indicator is a volatility band. The unknown is how sigma is made; part 1 finds it.
PART 1  sigma: dozens of estimators made only from data BEFORE each session vs the 7 sigmas read off the charts.
PART 2  calibration 2011-2026: how often the day's high really passes each level vs the claimed probability.
PART 3  trading the levels (fade the first touch, and the breakout), costs included, chosen on 2011-2019,
        judged on 2020-2026, against the same rules at RANDOM sigma multiples (do these levels beat any level?).
Report: hodlod_report.md"""
import os, sys, math, itertools
import numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data"))
TICK = {"NQ": 0.25, "ES": 0.25}; COST = {"NQ": 1.0, "ES": 0.5}           # round trip, points (slippage + fees)
# sigma read off the screenshots: (market, session date, model open, sigma in points)
TARGETS = [("NQ", "2026-09-14", 29291.5, 280.6), ("NQ", "2026-09-18", 29722.7, 274.2), ("NQ", "2026-09-24", 30779.0, 270.8),
           ("NQ", "2026-09-29", 30558.1, 333.2), ("NQ", "2026-09-30", 30655.7, 274.8), ("NQ", "2026-10-01", 30703.7, 288.7),
           ("ES", "2026-12-03", 7405.5, 65.4)]
PHI_INV = {58: 0.8064, 64: 0.9154, 80: 1.2816, 88: 1.5548}
LEVELS = {"A_up_in": 0.745, "A_up_out": 0.855, "A_dn_in": 0.560, "A_dn_out": 0.645, "64": 0.9154, "58": 0.8064,
          "80": 1.2816, "B_in": 1.350, "88": 1.5548}

def load(m):
    p = os.path.join(DATA, "databento", m + ".npz")
    fs = {"NQ": ["nov_full_1m.csv", "recent_all_1m.csv"], "ES": ["nov_full_1m_ES.csv", "recent_all_1m_ES.csv"]}[m]
    d = pd.concat([pd.read_csv(os.path.join(H, "..", "botnq", f)) for f in fs]).drop_duplicates(["date", "ny"])
    t = pd.to_datetime(d.date + " " + d.ny); t = t.where(d.ny.str[:2].astype(int) < 18, t - pd.Timedelta(days=1))
    csv = pd.DataFrame({k: d[k].values for k in "ohlc"}, index=pd.DatetimeIndex(t.values))   # Oct-Dec 2026 (botnq)
    if os.path.exists(p):
        z = np.load(p); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
        df = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t)
        df = pd.concat([df, csv[csv.index > df.index.max()]])                       # extend to 17 Dec with the CSVs
    else:
        df = csv; print(f"!! {m}.npz not found - demo on the 2-month CSVs")
    df = df[np.isfinite(df.o) & np.isfinite(df.c) & (df.h >= df.l)].sort_index(); df = df[~df.index.duplicated()]
    return df

def sessions(df):
    """one row per 18:00-17:00 NY session, plus per-session realized variance at several samplings"""
    key = (df.index + pd.Timedelta(hours=6)).normalize()                       # 18:00 -> next calendar day
    df = df.assign(s=key, mn=(df.index.hour * 60 + df.index.minute))
    out = []; arrs = {}
    for s, g in df.groupby("s"):
        if s.weekday() >= 5 or len(g) < 600: continue
        c = g.c.values; row = dict(s=s, o=g.o.values[0], h=g.h.max(), l=g.l.min(), c=c[-1], n=len(g))
        for m in (1, 5, 15, 30, 60):
            r = np.diff(np.log(c[::m])); row[f"rv{m}"] = (r ** 2).sum()
        rth = g[(g.mn >= 570) & (g.mn < 960)]
        if len(rth) > 300:
            r = np.diff(np.log(rth.c.values[::5])); row["rvrth5"] = (r ** 2).sum()
        ov = g[(g.mn >= 1080) | (g.mn < 570)]
        if len(ov) > 300:
            r = np.diff(np.log(ov.c.values[::5])); row["rvon5"] = (r ** 2).sum()
        out.append(row); arrs[s] = (g.h.values, g.l.values, g.c.values, g.mn.values)
    S = pd.DataFrame(out).set_index("s"); return S, arrs

def estimators(S):
    """every candidate sigma (as a fraction of price) using only sessions BEFORE the one it is for"""
    E = {}; pc = S.c.shift(); r = np.log(S.c / pc)
    tr = np.maximum(S.h - S.l, np.maximum((S.h - pc).abs(), (S.l - pc).abs())) / S.o
    hl = np.log(S.h / S.l); pk = hl ** 2 / (4 * np.log(2))
    gk = 0.5 * hl ** 2 - (2 * np.log(2) - 1) * np.log(S.c / S.o) ** 2
    for n in (1, 2, 3, 5, 10, 14, 20, 30, 60, 120, 250):
        for m in (1, 5, 15, 30, 60): E[f"RV{m}m_{n}d"] = np.sqrt(S[f"rv{m}"].rolling(n).mean().shift(1))
        if "rvrth5" in S: E[f"RVrth5m_{n}d"] = np.sqrt(S.rvrth5.rolling(n, min_periods=max(1, n // 2)).mean().shift(1))
        if "rvon5" in S: E[f"RVon5m_{n}d"] = np.sqrt(S.rvon5.rolling(n, min_periods=max(1, n // 2)).mean().shift(1))
        if n >= 2: E[f"stdret_{n}d"] = r.rolling(n).std().shift(1)
        E[f"ATR_{n}d"] = tr.rolling(n).mean().shift(1); E[f"park_{n}d"] = np.sqrt(pk.rolling(n).mean().shift(1))
        E[f"GK_{n}d"] = np.sqrt(gk.clip(lower=0).rolling(n).mean().shift(1))
        E[f"absret_{n}d"] = r.abs().rolling(n).mean().shift(1)
    for lam in (0.8, 0.9, 0.94, 0.97):
        E[f"EWMA_RV5m_{lam}"] = np.sqrt(S.rv5.ewm(alpha=1 - lam, adjust=False).mean().shift(1))
        E[f"EWMA_ret2_{lam}"] = np.sqrt((r ** 2).ewm(alpha=1 - lam, adjust=False).mean().shift(1))
    return pd.DataFrame(E)

def fit(Sm, Em):
    rows = []; L = ["## Part 1 - what sigma is", "", "| market | session | model open | data open | open diff | sigma read | sigma % |", "|---|---|---|---|---|---|---|"]
    pts = []
    for m, d, o, sg in TARGETS:
        s = pd.Timestamp(d)
        if s not in Sm[m].index: L.append(f"| {m} | {d} | {o} | not in data | | {sg} | |"); continue
        do = Sm[m].loc[s, "o"]; L.append(f"| {m} | {d} | {o:.1f} | {do:.2f} | {do - o:+.1f} | {sg} | {sg / o * 100:.3f}% |")
        pts.append((m, s, sg / o))
    L += ["", "(open diff = data's 18:00 open minus the open implied by the chart; a constant offset = a different contract month)", ""]
    if len(pts) < 3: L.append("too few target sessions in the data"); return L, None
    for name in Em["NQ"].columns:
        ratios = []
        for m, s, sp in pts:
            v = Em[m].loc[s, name] if name in Em[m].columns and s in Em[m].index else np.nan
            ratios.append(v / sp)
        ratios = np.array(ratios, float)
        if np.isnan(ratios).any(): continue
        rows.append((name, ratios.mean(), ratios.std() / ratios.mean(), ratios))
    rows.sort(key=lambda x: x[2])
    L += ["Best estimators (ratio = estimator / chart sigma; a good match has the SAME ratio on every day, CV small):", "",
          "| estimator | mean ratio | CV | ratio per day |", "|---|---|---|---|"]
    for name, mu, cv, rr in rows[:20]: L.append(f"| {name} | {mu:.3f} | {cv * 100:.1f}% | " + " ".join(f"{x:.2f}" for x in rr) + " |")
    return L, (rows[0][0], rows[0][1]) if rows else None

def phi(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def calib(S, sig, m):
    L = [f"### {m}: how often the session really reaches each level (2011-2026)", "",
         "| level | k | claimed P(touch) | high reaches (up) | low reaches (down) |", "|---|---|---|---|---|"]
    ok = sig.notna() & (sig > 0); S = S[ok]; sg = sig[ok]
    up = (S.h - S.o) / (S.o * sg); dn = (S.o - S.l) / (S.o * sg)
    for name, k in sorted(LEVELS.items(), key=lambda x: x[1]):
        L.append(f"| {name} | {k:.3f} | {2 * (1 - phi(k)) * 100:.0f}% | {(up >= k).mean() * 100:.0f}% | {(dn >= k).mean() * 100:.0f}% |")
    L += ["", f"median high-excursion {up.median():.2f} sigma, low-excursion {dn.median():.2f} sigma (random walk: 0.674)", ""]
    return L

def trade_all(S, arrs, sig, m, ks, stop_add, tgt, mode, t_end=960):
    """every session: fade (or break) the first touch of open +/- k*sigma; stop = k+stop_add sigma beyond; target in R or 'open'.
    returns per-session R (long side and short side summed as separate trades)"""
    tk = TICK[m]; res = []
    for s, row in S.iterrows():
        sgv = sig.get(s, np.nan)
        if not np.isfinite(sgv) or sgv <= 0: continue
        hh, ll, cc, mn = arrs[s]; o = row.o; unit = o * sgv
        end = np.nonzero((mn >= t_end) & (mn < 1080))[0]; e = end[0] if len(end) else len(cc) - 1
        for side in (1, -1):                           # side +1 = the HIGH level, -1 = the LOW level
            k = ks[0] if side == 1 else ks[1]
            lvl = o + side * k * unit
            touch = (hh[:e] >= lvl + tk) if side == 1 else (ll[:e] <= lvl - tk)
            if not touch.any(): continue
            i = touch.argmax(); d = -side if mode == "fade" else side      # trade direction
            stop = lvl - d * stop_add * unit; risk = abs(lvl - stop)
            tp = o if tgt == "open" else lvl + d * tgt * risk
            if (tp - lvl) * d <= 0: continue
            H2, L2 = hh[i:e + 1], ll[i:e + 1]
            hs = (L2 <= stop) if d == 1 else (H2 >= stop); ht = (H2 >= tp) if d == 1 else (L2 <= tp)
            js = hs.argmax() if hs.any() else 10 ** 9; jt = ht.argmax() if ht.any() else 10 ** 9
            if jt == 0: jt = 10 ** 9 if not ht[1:].any() else ht[1:].argmax() + 1   # target can't fill on the entry bar
            if js <= jt and js < 10 ** 9: px = stop
            elif jt < 10 ** 9: px = tp
            else: px = cc[e]
            res.append((s.year, (px - lvl) * d / risk - COST[m] / risk, (px - lvl) * d))
    return np.array(res) if res else np.zeros((0, 3))

def trading(S, arrs, sig, m, rng):
    L = [f"### {m}: trading the levels", ""]
    grid = []
    named = [("A zones", (0.80, 0.6025)), ("64/58 lines", (0.9154, 0.8064)), ("80 lines", (1.2816, 1.2816)),
             ("B zones", (1.4525, 1.4525)), ("88 lines", (1.5548, 1.5548))]
    for (lname, ks), mode, sa, tg in itertools.product(named, ["fade", "break"], [0.15, 0.3, 0.5], [1, 2, 3, "open"]):
        if mode == "break" and tg == "open": continue
        R = trade_all(S, arrs, sig, m, ks, sa, tg, mode)
        if len(R) == 0: continue
        isr, oos = R[R[:, 0] < 2020], R[R[:, 0] >= 2020]
        grid.append(dict(levels=lname, ks=ks, mode=mode, stop=sa, tgt=tg, n_is=len(isr), R_is=isr[:, 1].mean() if len(isr) else np.nan,
                         n_oos=len(oos), R_oos=oos[:, 1].mean() if len(oos) else np.nan, win_oos=(oos[:, 1] > 0).mean() * 100 if len(oos) else np.nan,
                         pts_oos=oos[:, 2].mean() if len(oos) else np.nan))
    G = pd.DataFrame(grid)
    if G.empty: return L + ["no trades"]
    G.to_csv(os.path.join(H, f"grid_{m}.csv"), index=False)
    key = "R_is" if (G.n_is >= 100).any() else "R_oos"                       # demo data has no 2011-19
    best = G[G.n_is >= 100] if key == "R_is" else G
    best = best.sort_values(key, ascending=False).head(10)
    L += ["| levels | mode | stop beyond | target | n 2011-19 | avg R 2011-19 | n 2020-26 | avg R 2020-26 | win 2020-26 | pts 2020-26 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in best.itertuples():
        L.append(f"| {r.levels} | {r.mode} | {r.stop} sigma | {r.tgt} | {r.n_is} | {r.R_is:+.3f} | {r.n_oos} | {r.R_oos:+.3f} | {r.win_oos:.0f}% | {r.pts_oos:+.1f} |")
    # placebo: the best in-sample rule at random sigma multiples
    b = best.iloc[0]; pl = []
    for _ in range(40):
        kk = (rng.uniform(0.5, 1.7), rng.uniform(0.5, 1.7))
        R = trade_all(S, arrs, sig, m, kk, b.stop, b.tgt, b["mode"]); oos = R[R[:, 0] >= 2020]
        if len(oos) > 30: pl.append(oos[:, 1].mean())
    pl = np.array(pl)
    if len(pl):
        L += ["", f"placebo - the #1 rule at 40 random levels (k 0.5-1.7), 2020-26 avg R: median {np.median(pl):+.3f}, "
              f"best {pl.max():+.3f}; the indicator's level beats {(pl < b.R_oos).mean() * 100:.0f}% of random levels", ""]
    return L

def main():
    rng = np.random.default_rng(3); Sm, Am, Em = {}, {}, {}
    for m in ("NQ", "ES"):
        df = load(m); Sm[m], Am[m] = sessions(df); Em[m] = estimators(Sm[m])
        print(f"{m}: {len(Sm[m])} sessions {Sm[m].index[0].date()} -> {Sm[m].index[-1].date()}")
    rep = ["# HOD/LOD levels indicator - rebuilt and tested", "", __doc__.split("\n", 1)[1], ""]
    L, best = fit(Sm, Em); rep += L
    if best is None: best = ("RV5m_3d", 1.0); rep.append("(using RV5m_3d as a stand-in)")
    name, ratio = best; rep += ["", f"**sigma used below: {name} / {ratio:.3f}**", "", "## Part 2 - calibration", ""]
    for m in ("NQ", "ES"):
        sig = Em[m][name] / ratio; rep += calib(Sm[m], sig, m)
    rep += ["## Part 3 - trading", "", "fade = limit at the level (fills only when price trades 1 tick through), stop k+X sigma further,",
            "target in R or back to the open; break = stop order through the level. One trade per level side per day, flat at 16:00 NY.", ""]
    for m in ("NQ", "ES"):
        sig = Em[m][name] / ratio; rep += trading(Sm[m], Am[m], sig, m, rng)
    txt = "\n".join(rep); open(os.path.join(H, "hodlod_report.md"), "w", encoding="utf-8").write(txt); print(txt)

if __name__ == "__main__":
    main()
