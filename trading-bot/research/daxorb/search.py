"""DAX opening-range: wide factor search, chosen on 2012-2019, judged ONCE on 2020-2026. Run on the PC:
    cd C:\\Users\\User\\bigbrands\\trading-bot\\research\\daxorb
    python search.py
Data: $EDGE_DATA/duka/DEUIDXEUR.npz (HistData GRXEUR via multi/histdata_fetch.py). Cost 1.3 pts per round trip.
Factors (144,000 versions):
  clock  : New York clock (video) or Frankfurt clock (box always at Frankfurt's real open, no DST drift)
  box    : first hour / first 30 min / from 30 min before the open to the end of the first hour
  signal : 15-min close at 15 / 30 / 60 / 90 min after the box ends; entry at the next minute's open
  stop   : 3 / 5 / 7 / 10 x ATR(14, 15m) or the far side of the box
  target : none / 1R / 2R / 3R (stop wins a same-minute tie)
  exit   : 07:00 / 08:30 / 09:30 / 11:00 / 11:30 New York (13:00 ... 17:30 Frankfurt)
  trend  : none / EMA10 / EMA20 / EMA50 of the daily close / signal price vs yesterday's close
  day    : all / no Tuesday / no Monday / no Friday
  box size: all / narrow / wide (vs the median of the previous 20 boxes)
Honesty: score = t-stat of R on 2012-2019 (>= 150 trades). The 2020-2026 numbers of the chosen versions are only
read, never used to choose. Also shown: how the top 50 do out of sample, the video rule, a random-sign placebo,
and a NOISE TEST: the whole search repeated 20 times on data with the edge removed, to see how high a "best" gets by luck.
Report: search_report.md"""
import os, sys, itertools, time
import numpy as np, pandas as pd

DATA = os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")); H = os.path.dirname(os.path.abspath(__file__))
COST, SPLIT = 1.3, 2020
CLOCKS = {"NY": ("America/New_York", 180), "FRA": ("Europe/Berlin", 540)}       # local minute of Frankfurt's open
BOXES = {"1h": (0, 60), "30m": (0, 30), "pre+1h": (-30, 60)}
SIGS = [15, 30, 60, 90]; STOPS = ["3atr", "5atr", "7atr", "10atr", "box"]; TGTS = [0, 1, 2, 3]
EXITS_NY = [420, 510, 570, 660, 690]                                              # 07:00 08:30 09:30 11:00 11:30
TRENDS = ["none", "ema10", "ema20", "ema50", "prevc"]; DAYS = ["all", "noTue", "noMon", "noFri"]; VOLS = ["all", "narrow", "wide"]

def load(p=None):
    p = p or os.path.join(DATA, "duka", "DEUIDXEUR.npz")
    if not os.path.exists(p): sys.exit(f"!! {p} not found - run: python trading-bot\\research\\multi\\histdata_fetch.py GRXEUR")
    z = np.load(p); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True)
    df = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t)
    df = df[np.isfinite(df.c) & (df.h >= df.l)]; df = df[~df.index.duplicated()].sort_index()
    print(f"DAX: {df.index[0]} -> {df.index[-1]}, {len(df):,} minutes"); return df

def daily(df):
    ny = df.index.tz_convert("America/New_York").tz_localize(None)
    sess = (ny + pd.Timedelta(hours=7)).normalize(); dc = df.c.groupby(sess.values).last(); dc.index = pd.DatetimeIndex(dc.index)
    tr = {"prevc_val": dc.shift(1)}
    for n in (10, 20, 50): tr[f"ema{n}"] = np.sign(dc - dc.ewm(span=n, adjust=False).mean()).shift(1)
    return pd.DataFrame(tr)

def grid(df, clock):
    tz, op = CLOCKS[clock]; loc = df.index.tz_convert(tz).tz_localize(None)
    S = op - 30; E = (EXITS_NY[-1] - 180) + op; W = E - S                         # window: 30 min before open .. last exit
    mm = loc.hour * 60 + loc.minute; dd = loc.normalize(); sel = (mm >= S) & (mm < E)
    days = pd.DatetimeIndex(np.unique(dd[sel])); days = days[days.day_of_week < 5]; di = pd.Series(np.arange(len(days)), index=days)
    x = df[sel]; d2 = dd[sel]; ok = d2.isin(days); x, d2, m2 = x[ok], d2[ok], mm[sel][ok]
    r = di.loc[d2].values; c = (m2 - S).values
    G = {k: np.full((len(days), W), np.nan) for k in "ohlc"}
    for k in "ohlc": G[k][r, c] = x[k].values
    cnt = np.isfinite(G["c"]).sum(1); keep = cnt >= 0.6 * W
    C = pd.DataFrame(G["c"]).ffill(axis=1).bfill(axis=1).values
    for k in "ohl": G[k] = np.where(np.isfinite(G[k]), G[k], C)
    G["c"] = C
    b15 = pd.DataFrame({"h": df.h.values, "l": df.l.values, "c": df.c.values}, index=loc).resample("15min").agg({"h": "max", "l": "min", "c": "last"}).dropna()
    tr = np.maximum(b15.h - b15.l, np.maximum((b15.h - b15.c.shift()).abs(), (b15.l - b15.c.shift()).abs()))
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    return {k: v[keep] for k, v in G.items()}, days[keep], S, atr

def run():
    t0 = time.time(); df = load(); D = daily(df); res = {}; meta = {}
    for clock in CLOCKS:
        G, days, S, atr = grid(df, clock); op = CLOCKS[clock][1]; n = len(days)
        sess = days                                                                # morning local date = NY session date
        ema = {k: D[k].reindex(sess).values for k in ("ema10", "ema20", "ema50")}; prevc = D["prevc_val"].reindex(sess).values
        wd = days.day_of_week.values; yr = days.year.values
        for bname, (b0, b1) in BOXES.items():
            i0, i1 = op + b0 - S, op + b1 - S
            bh, bl = G["h"][:, i0:i1].max(1), G["l"][:, i0:i1].min(1); bsz = bh - bl
            med = pd.Series(bsz).rolling(20).median().shift(1).values
            for sg in SIGS:
                s = i1 + sg                                                        # entry column
                sc = G["c"][:, s - 1]; side = np.where(sc > bh, 1, np.where(sc < bl, -1, 0))
                ent = G["o"][:, s]
                a = atr.reindex(days + pd.Timedelta(minutes=S + s - 15)).values
                Hs, Ls, Cs = G["h"][:, s:], G["l"][:, s:], G["c"][:, s:]
                sd_ = side[:, None]
                adv = np.where(sd_ > 0, ent[:, None] - Ls, Hs - ent[:, None]); fav = np.where(sd_ > 0, Hs - ent[:, None], ent[:, None] - Ls)
                cadv = np.maximum.accumulate(adv, 1); cfav = np.maximum.accumulate(fav, 1); cl = sd_ * (Cs - ent[:, None])
                M = Hs.shape[1]; BIG = 10 ** 6
                def first(cm, lvl):
                    h = cm >= lvl[:, None]; return np.where(h.any(1), h.argmax(1), BIG)
                trend_ok = {"none": np.ones(n, bool), "prevc": np.sign(sc - prevc) == side}
                for k in ("ema10", "ema20", "ema50"): trend_ok[k] = ema[k] == side
                for st in STOPS:
                    dist = (float(st[:-3]) * a) if st != "box" else np.where(side > 0, ent - bl, bh - ent) + 1.0
                    valid = (side != 0) & np.isfinite(dist) & (dist > 0) & np.isfinite(ent)
                    dist = np.where(valid, dist, 1.0); si = first(cadv, dist)
                    for tg in TGTS:
                        ti = first(cfav, tg * dist) if tg else np.full(n, BIG)
                        for ex in EXITS_NY:
                            k = (ex - 180) + op - S - s                            # bars held
                            if k < 1: continue
                            last = min(k, M) - 1
                            pts = np.where((si <= last) & (si <= ti), -dist, np.where(ti <= last, tg * dist, cl[:, last]))
                            R = np.where(valid, (pts - COST) / dist, np.nan)
                            key = (clock, bname, sg, st, tg, ex); res[key] = R; meta[key] = (yr, wd, bsz, med, trend_ok, days)
        print(f"{clock}: grid done, {time.time() - t0:.0f}s")
    return res, meta

def score(R):
    R = R[np.isfinite(R)]
    if len(R) < 2: return len(R), np.nan, np.nan
    return len(R), R.mean(), R.mean() / (R.std(ddof=1) + 1e-12) * np.sqrt(len(R))

def eq_dd(R, risk=0.03):
    R = R[np.isfinite(R)]
    if len(R) == 0: return 1, 0
    e = np.cumprod(1 + risk * R); return e[-1], (1 - e / np.maximum.accumulate(e)).max() * 100

def masks(meta_k):
    yr, wd, bsz, med, trend_ok, days = meta_k; out = []
    for tr, dy, vo in itertools.product(TRENDS, DAYS, VOLS):
        m = trend_ok[tr].copy()
        if dy == "noTue": m &= wd != 1
        if dy == "noMon": m &= wd != 0
        if dy == "noFri": m &= wd != 4
        if vo == "narrow": m &= bsz < med
        if vo == "wide": m &= bsz >= med
        out.append(m)
    return out

def best_noise_t(res, meta, runs=20):
    """the same search on data with NO edge: each day's result gets a random sign (same sign for every version that
    day), then the best in-sample t is recorded. If the real best t is not above these, the 'winner' is noise."""
    rng = np.random.default_rng(7); keys = list(res); M0 = {}; out = []
    for key in keys: M0[key] = masks(meta[key])
    ndays = {k: len(v) for k, v in res.items()}
    for i in range(runs):
        flips = {}; best = -9
        for key in keys:
            yr = meta[key][0]; n = ndays[key]; dk = (key[0], n)
            if dk not in flips: flips[dk] = rng.choice([1.0, -1.0], n)
            R = res[key] * flips[dk]; isn = yr < SPLIT
            for m in M0[key]:
                r = R[m & isn]; r = r[np.isfinite(r)]
                if len(r) >= 150:
                    t = r.mean() / (r.std(ddof=1) + 1e-12) * np.sqrt(len(r))
                    if t > best: best = t
        out.append(best); print(f"noise run {i + 1}/{runs}: best in-sample t {best:.2f}")
    return np.array(out)

def main():
    res, meta = run(); rows = []
    for key, R in res.items():
        yr, wd, bsz, med, trend_ok, days = meta[key]
        for tr, dy, vo in itertools.product(TRENDS, DAYS, VOLS):
            m = trend_ok[tr].copy()
            if dy == "noTue": m &= wd != 1
            if dy == "noMon": m &= wd != 0
            if dy == "noFri": m &= wd != 4
            if vo == "narrow": m &= bsz < med
            if vo == "wide": m &= bsz >= med
            r = np.where(m, R, np.nan); ins, oos = r[yr < SPLIT], r[yr >= SPLIT]
            ni, mi, ti = score(ins); no, mo, to = score(oos)
            rows.append(key + (tr, dy, vo, ni, mi, ti, no, mo, to))
    cols = ["clock", "box", "sig", "stop", "tgt", "exit", "trend", "day", "vol", "n_is", "R_is", "t_is", "n_oos", "R_oos", "t_oos"]
    T = pd.DataFrame(rows, columns=cols); T.to_csv(os.path.join(H, "search_all.csv"), index=False)
    C = T[(T.n_is >= 150)].sort_values("t_is", ascending=False)
    fmt = lambda r: (f"| {r.clock} {r.box} +{r.sig}m {r.stop} T{r.tgt} x{r.exit // 60:02d}:{r.exit % 60:02d} {r.trend} {r.day} {r.vol} | "
                     f"{r.n_is} | {r.R_is:+.3f} | {r.t_is:.2f} | {r.n_oos} | {r.R_oos:+.3f} | {r.t_oos:.2f} |")
    L = ["# DAX factor search", "", __doc__.split("\n", 1)[1], "", f"versions scored: {len(T):,}; with >= 150 in-sample trades: {len(C):,}", "",
         "## Top 15 by in-sample t (2012-2019) and what they did after (2020-2026)", "",
         "| version | n IS | avg R IS | t IS | n OOS | avg R OOS | t OOS |", "|---|---|---|---|---|---|---|"]
    L += [fmt(r) for r in C.head(15).itertuples()]
    top = C.head(50)
    L += ["", f"top 50 in-sample: {int((top.R_oos > 0).sum())} of 50 positive out of sample; median OOS avg R {top.R_oos.median():+.3f}; "
          f"median OOS t {top.t_oos.median():.2f}", f"all versions: median OOS avg R {T.R_oos.median():+.3f} (the 'nothing' level)", ""]
    v = T[(T.clock == "NY") & (T.box == "1h") & (T.sig == 60) & (T.stop == "7atr") & (T.tgt == 0) & (T.exit == 660) & (T.trend == "ema20") & (T.day == "noTue") & (T.vol == "all")]
    L += ["video rule:", "", "| version | n IS | avg R IS | t IS | n OOS | avg R OOS | t OOS |", "|---|---|---|---|---|---|---|"] + [fmt(r) for r in v.itertuples()]
    # the #1 in detail
    b = C.iloc[0]; key = (b.clock, b.box, b.sig, b.stop, b.tgt, b.exit); R = res[key]; yr, wd, bsz, med, trend_ok, days = meta[key]
    m = trend_ok[b.trend].copy()
    if b.day == "noTue": m &= wd != 1
    if b.day == "noMon": m &= wd != 0
    if b.day == "noFri": m &= wd != 4
    if b.vol == "narrow": m &= bsz < med
    if b.vol == "wide": m &= bsz >= med
    r = np.where(m, R, np.nan); oos = r[yr >= SPLIT]; o = oos[np.isfinite(oos)]
    rng = np.random.default_rng(1); sims = np.array([(o * rng.choice([1, -1], len(o))).sum() for _ in range(1000)])
    e, dd = eq_dd(oos); win = (o > 0).mean() * 100
    L += ["", "## #1 in-sample version, out of sample only (2020-2026)", "", f"trades {len(o)}, win {win:.0f}%, avg R {o.mean():+.3f}, "
          f"3% risk compounded x{e:.2f}, max DD {dd:.0f}%, random-sign placebo p = {(sims >= o.sum()).mean():.3f}", "",
          "| year | trades | avg R | sum R |", "|---|---|---|---|"]
    for y in sorted(set(yr)):
        g = r[(yr == y) & np.isfinite(r)]
        if len(g): L.append(f"| {y} | {len(g)} | {g.mean():+.3f} | {g.sum():+.1f} |")
    # robustness: how each factor value does among the top 200
    L += ["", "## What the top 200 in-sample versions have in common (share of each value)", ""]
    t2 = C.head(200)
    for f in ["clock", "box", "sig", "stop", "tgt", "exit", "trend", "day", "vol"]:
        L.append(f"- {f}: " + ", ".join(f"{k} {v / len(t2) * 100:.0f}%" for k, v in t2[f].value_counts().items()))
    nz = best_noise_t(res, meta, int(os.environ.get("NOISE_RUNS", 20)))
    L += ["", "## Noise test: the same search on data with the edge removed (random sign per day)", "",
          f"real best in-sample t {C.t_is.iloc[0]:.2f}; noise best t: median {np.median(nz):.2f}, max {nz.max():.2f} "
          f"({int((nz >= C.t_is.iloc[0]).sum())} of {len(nz)} noise runs beat the real one)"]
    txt = "\n".join(L); open(os.path.join(H, "search_report.md"), "w", encoding="utf-8").write(txt); print(txt)

if __name__ == "__main__":
    main()
