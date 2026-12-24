"""Frankfurt opening-range breakout (from a YouTube video, 23 Dec 2026) - honest test. Run on the PC:
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research\\daxorb
    python orb.py
Rule (all times New York):
  box   = high / low of 03:00-03:59 (Frankfurt's first hour)
  signal= close of the 15-min bar 04:45-04:59: above box -> long, below -> short, inside -> no trade
  trend = yesterday's daily close (17:00 NY session) vs its EMA20: longs only above, shorts only below
  entry = open of 05:00; stop = 7 x ATR(14) of 15-min bars; no target; exit at 11:00; no Tuesdays; 1 trade a day
Video claim: 10 years, 100K -> ~450K at 3 % risk per trade, max drawdown ~11 %.
Markets: DAX (Dukascopy DEUIDXEUR, $EDGE_DATA/duka), NQ and ES (Databento, $EDGE_DATA/databento) - MFFU is CME only,
so NQ / ES decide if this is usable. NQ / ES also get a US-session copy (box 09:30-10:29, signal bar 10:30-10:44,
exit 15:55). Results in R net of costs; compounding at 3 % risk. Checks: by year, halves, with / without Tuesday,
with / without trend filter, 500 random-direction placebos. Report: orb_report.md"""
import os, sys
import numpy as np, pandas as pd

DATA = os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data"))
COST = {"DAX": 1.3, "NQ": 1.0, "ES": 0.5}       # round-trip cost in index points (spread/slippage + commission)
PV = {"DAX": 1.0, "NQ": 2.0, "ES": 5.0}         # $ per point: DAX shown per 1 EUR/pt CFD, NQ / ES per micro
H = os.path.dirname(os.path.abspath(__file__))

def load(m):
    if m == "DAX": p = os.path.join(DATA, "duka", "DEUIDXEUR.npz")
    else: p = os.path.join(DATA, "databento", m + ".npz")
    if not os.path.exists(p):
        if m != "NQ": print("!!", m, "data not found at", p); return None
        p2 = os.path.join(H, "..", "botnq", "nov_full_1m.csv")
        print("!! NQ.npz not found - demo on the 2-month CSV"); d = pd.read_csv(p2)
        t = pd.to_datetime(d.date + " " + d.ny)                     # 'date' is the session date; fix evening rows
        t = t.where(d.ny.str[:2].astype(int) < 18, t - pd.Timedelta(days=1))
        return pd.DataFrame({k: d[k].values for k in "ohlc"}, index=t).sort_index()
    z = np.load(p); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t)
    df = df[np.isfinite(df.o) & np.isfinite(df.c) & (df.h >= df.l)].sort_index()
    df = df[~df.index.duplicated()]; print(f"{m}: {df.index[0]} -> {df.index[-1]}, {len(df):,} 1-min bars"); return df

def trades(df, m, box=(180, 240), sig=(285, 300), exit_min=660, atr_mult=7.0):
    mn = (df.index.hour * 60 + df.index.minute).values
    sess = (df.index + pd.Timedelta(hours=7)).normalize()                         # 17:00 NY session day
    dc = df.c.groupby(sess).last(); ema = dc.ewm(span=20, adjust=False).mean()
    trend = pd.Series(np.sign(dc.values - ema.values), index=dc.index).shift(1)    # yesterday's close vs EMA20
    b15 = df.resample("15min").agg({"h": "max", "l": "min", "c": "last"}).dropna()
    tr = np.maximum(b15.h - b15.l, np.maximum((b15.h - b15.c.shift()).abs(), (b15.l - b15.c.shift()).abs()))
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()                                # Wilder ATR(14), 15m
    O, Hh, L, C = df.o.values, df.h.values, df.l.values, df.c.values
    day = df.index.normalize(); out = []
    starts = np.r_[0, np.nonzero(day[1:] != day[:-1])[0] + 1]; ends = np.r_[starts[1:], len(df)]
    for s, e in zip(starts, ends):
        d = day[s]
        if d.weekday() >= 5: continue
        mm = mn[s:e]
        bx = (mm >= box[0]) & (mm < box[1]); sg = (mm >= sig[0]) & (mm < sig[1])
        if bx.sum() < 40 or sg.sum() < 10: continue
        bh, bl = Hh[s:e][bx].max(), L[s:e][bx].min()
        sc = C[s:e][sg][-1]
        side = 1 if sc > bh else -1 if sc < bl else 0
        if side == 0: continue
        k = s + np.nonzero(mm >= sig[1])[0]
        if len(k) == 0: continue
        i0 = k[0]; sbar = d + pd.Timedelta(minutes=sig[0])
        if sbar not in atr.index: continue
        a = atr.loc[sbar]; ent = O[i0]; stop = ent - side * atr_mult * a; risk = atr_mult * a
        j1 = s + np.nonzero(mm < exit_min)[0][-1] if (mm < exit_min).any() else i0
        px = None
        for j in range(i0, j1 + 1):
            if (side == 1 and L[j] <= stop) or (side == -1 and Hh[j] >= stop): px = stop; break
        if px is None: px = C[j1]
        pts = (px - ent) * side - COST[m]
        out.append(dict(day=d, side=side, trend=trend.get(d, 0), pts=pts, R=pts / risk, risk=risk, stopped=px == stop))
    return pd.DataFrame(out)

def stats(t, risk=0.03):
    if len(t) == 0: return dict(n=0)
    eq = np.cumprod(1 + risk * t.R.values); dd = 1 - eq / np.maximum.accumulate(eq)
    yrs = max((t.day.iloc[-1] - t.day.iloc[0]).days / 365.25, 0.1)
    return dict(n=len(t), win=(t.pts > 0).mean() * 100, avgR=t.R.mean(), pts=t.pts.mean(), totR=t.R.sum(),
                mult=eq[-1], cagr=(eq[-1] ** (1 / yrs) - 1) * 100, mdd=dd.max() * 100, stopped=t.stopped.mean() * 100)

def row(name, t, m):
    s = stats(t)
    if s["n"] == 0: return f"| {name} | 0 | | | | | | |"
    return (f"| {name} | {s['n']} | {s['win']:.0f}% | {s['pts']:+.1f} (${s['pts'] * PV[m]:+.0f}) | {s['avgR']:+.3f} | "
            f"x{s['mult']:.2f} ({s['cagr']:+.1f}%/y) | {s['mdd']:.0f}% | {s['stopped']:.0f}% |")

def placebo(t, n=500, seed=1):
    """same days, same stops, random direction: approximate by flipping each trade's sign at random.
    (exact for no-stop exits; stops make it approximate, so we also report the share of stopped trades)"""
    rng = np.random.default_rng(seed); R = t.R.values; base = R.sum()
    sims = np.array([(R * rng.choice([1, -1], len(R))).sum() for _ in range(n)])
    return (sims >= base).mean()

def section(m, df, label, **kw):
    a = trades(df, m, **kw)
    if len(a) == 0: return [f"### {m} {label}: no trades", ""]
    a["dow"] = a.day.dt.weekday; a["year"] = a.day.dt.year
    rule = a[(a.dow != 1) & (a.side == a.trend)]
    L = [f"### {m} - {label}", "",
         "| version | trades | win | avg pts ($) | avg R | 3% risk compounded | max DD | stopped |", "|---|---|---|---|---|---|---|---|",
         row("video rule (trend, no Tue)", rule, m), row("with Tuesday", a[a.side == a.trend], m),
         row("no trend filter, no Tue", a[a.dow != 1], m), row("against trend (should be bad)", a[(a.dow != 1) & (a.side == -a.trend)], m),
         row("Tuesday only (trend)", a[(a.dow == 1) & (a.side == a.trend)], m)]
    h = len(rule) // 2
    L += [row("rule - first half", rule.iloc[:h], m), row("rule - second half", rule.iloc[h:], m), ""]
    if len(rule) >= 20: L += [f"placebo (random sign, 500 runs): p = {placebo(rule):.3f}  (below 0.05 = real direction edge)", ""]
    L += ["| year | trades | avg R | sum R |", "|---|---|---|---|"]
    for y, g in rule.groupby("year"): L.append(f"| {y} | {len(g)} | {g.R.mean():+.3f} | {g.R.sum():+.1f} |")
    L.append(""); return L

def main():
    rep = ["# Frankfurt opening-range breakout - results", "", __doc__.split("\n", 1)[1], ""]
    for m in [a for a in sys.argv[1:] if a in COST] or ["DAX", "NQ", "ES"]:
        df = load(m)
        if df is None: rep += [f"### {m}: no data", ""]; continue
        rep += section(m, df, "Frankfurt times (box 03:00-04:00, signal 05:00, exit 11:00)")
        if m != "DAX":
            rep += section(m, df, "US open copy (box 09:30-10:30, signal 10:45, exit 15:55)",
                           box=(570, 630), sig=(630, 645), exit_min=955)
    txt = "\n".join(rep); open(os.path.join(H, "orb_report.md"), "w", encoding="utf-8").write(txt); print(txt)

if __name__ == "__main__":
    main()
