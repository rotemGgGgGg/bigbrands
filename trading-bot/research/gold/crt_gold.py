"""CRT on Gold, 5-minute entries - many versions, EMA filters, a random control and a prop-challenge simulation.
(Built to check claims like '78% win rate, 97 of 100 challenges passed' on independent data.)

CRT: candle/range A is set; during the trade window price SWEEPS one side (trades beyond A's high or low) and a 5-min candle
closes back INSIDE A -> trade back into the range (sweep high -> short, sweep low -> long). Entry at that candle's close.
Versions (all fixed before the run):
  range  : asia 20:00-00:00 (trade 00:00-05:00) | frankfurt 02:00-03:00 (03:00-06:00) | london 03:00-04:00 (04:00-08:00)
           | ny 08:00-09:30 (09:30-12:00) | nyopen 09:30-10:30 (10:30-14:00) | h1 (every hour A, trade the next hour)
           | h4 (H4 candles from 18:00, trade the next H4)                        - New York time
  confirm: inside (first 5m close back inside after the sweep) | deep (sweep >= 20% of A's range) | mss (close back
           inside AND beyond the previous 5m candle's low/high = displacement)
  ema    : none | trend200 (5m EMA200: longs only above, shorts only below) | trendH1 (H1 EMA50 the same) | break20 (the
           entry candle closes beyond the 5m EMA20 in the trade direction)
  stop   : wick (sweep extreme + $0.10) | wick+ (+10% of A's range)            - never closer than $0.60
  target : 0.5R ('extreme', tight) | 1R | 1.5R | 2R | mid (A's middle) | opp (A's other side)
  time   : 60 / 120 / 240 minutes, and always out at the end of the trade window
Engine: 1-minute path after the entry (stop before target inside a minute), cost $0.35 per trade (spread + slippage +
commission, Dukascopy BID data), one trade per range (h1/h4: per candle), one position at a time.
CONTROL 'random': for every real trade, a random 5-min candle in the same window, a random direction, the same risk in
dollars and the same target rule. A small target wins often by geometry; only beating this control is an edge.
Choose on 2012-19, judge 2020-26 once. ALIVE = 2020-26 daily t >= 3.0 AND avgR above the random control.
PROP: the chosen version, 1% risk per trade, every week of 2020-26 as a start: pass = +8% before -10% total or -5% in a day.

    python multi\\duka.py XAUUSD          (free Dukascopy 1-minute gold, once)  - or the HistData zips, see load()
    python gold\\crt_gold.py
"""
import os, sys, itertools, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
COST, BUF, MIN_RISK = 0.35, 0.10, 0.60
RANGES = {"asia": (1200, 1440, 300), "frankfurt": (120, 180, 360), "london": (180, 240, 480), "ny": (480, 570, 720),
          "nyopen": (570, 630, 840), "h1": None, "h4": None}          # NY minute of day: A start, A end, trade until
CONFIRMS, EMAS, STOPS = ("inside", "deep", "mss"), ("none", "trend200", "trendH1", "break20"), ("wick", "wick+")
TGTS, TIMES = ("0.5R", "1R", "1.5R", "2R", "mid", "opp"), (60, 120, 240)


def load(path=None):
    """Gold 1-minute in New York time (t = NY wall-clock epoch minutes). Source 1: Dukascopy (multi/duka.py XAUUSD).
    Source 2: HistData zips (HISTDATA_COM_ASCII_XAUUSD_M1_<year>.zip in edge-data/histdata/) - their clock is EST
    WITHOUT daylight saving (UTC-5 all year), converted here to real New York time."""
    import glob, zipfile, io
    f = path or DATA + "duka/XAUUSD.npz"
    if os.path.exists(f):
        z = np.load(f)
        ny = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
        o, h, l, c = (z[k].astype(float) for k in "ohlc")
    else:
        zips = sorted(glob.glob(DATA + "histdata/*XAUUSD*.zip"))
        if not zips:
            raise SystemExit("No gold data. Either  python multi\\duka.py XAUUSD  (Dukascopy, may refuse)  or download the HistData\n"
                             "XAUUSD 1-minute zips (every year 2012 -> now) from\n"
                             "https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/xauusd\n"
                             "and put them unchanged in " + DATA + "histdata\\")
        parts = []
        for zf in zips:
            with zipfile.ZipFile(zf) as zz:
                n = [x for x in zz.namelist() if x.endswith(".csv")][0]
                parts.append(pd.read_csv(io.BytesIO(zz.read(n)), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"]))
        d = pd.concat(parts)
        utc = pd.to_datetime(d.t.astype(str), format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)
        ny = pd.DatetimeIndex(utc).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
        o, h, l, c = (d[k].values.astype(float) for k in "ohlc")
        print(f"HistData: {len(zips)} files", flush=True)
    t = ny.values.astype("datetime64[m]").astype(np.int64)
    k = np.argsort(t, kind="stable"); t = t[k]
    keep = np.r_[True, np.diff(t) > 0]
    return dict(t=t[keep], o=o[k][keep], h=h[k][keep], l=l[k][keep], c=c[k][keep])


def ema(x, n):
    a = 2.0 / (n + 1); out = np.empty_like(x); m = x[0]
    for i, v in enumerate(x):
        m = m + a * (v - m); out[i] = m
    return out


def five(M):
    """5-minute bars: start minute, o, h, l, c, index of the last minute; plus 5m EMA20/200 and H1 EMA50 at each bar close."""
    b = M["t"] // 5 * 5
    starts = np.flatnonzero(np.r_[True, b[1:] != b[:-1]]); ends = np.r_[starts[1:], len(b)] - 1
    B = dict(t=b[starts], o=M["o"][starts], h=np.maximum.reduceat(M["h"], starts), l=np.minimum.reduceat(M["l"], starts),
             c=M["c"][ends], last=ends)
    B["e20"], B["e200"] = ema(B["c"], 20), ema(B["c"], 200)
    hb = M["t"] // 60; hs = np.flatnonzero(np.r_[True, hb[1:] != hb[:-1]]); he = np.r_[hs[1:], len(hb)] - 1
    h50 = ema(M["c"][he], 50)                                          # H1 EMA50 known at the close of each hour
    hour_end_t = M["t"][he]
    pos = np.searchsorted(hour_end_t, M["t"][ends], side="right") - 1  # last completed hour at each 5m bar close
    B["h50"] = np.where(pos >= 0, h50[np.maximum(pos, 0)], np.nan)
    return B


def ranges(B, name):
    """-> list of (A high, A low, first 5m bar of the window, last 5m bar of the window) per range occurrence."""
    t = B["t"]; mod = t % 1440; day = t // 1440; out = []
    if name in ("h1", "h4"):
        n = 60 if name == "h1" else 240
        key = (t + 360) // n if name == "h4" else t // n                # H4 anchored at 18:00 NY
        st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en = np.r_[st[1:], len(t)] - 1
        for a in range(len(st) - 1):
            b0, b1 = st[a + 1], en[a + 1]
            if key[st[a + 1]] != key[st[a]] + 1: continue               # A and B must be consecutive candles
            out.append((B["h"][st[a]:en[a] + 1].max(), B["l"][st[a]:en[a] + 1].min(), b0, b1))
        return out
    a0, a1, w1 = RANGES[name]
    key = (t + (1440 - a0)) // 1440 if a0 >= 1200 else day      # an evening range belongs to the next day
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); cut = np.r_[cut, len(t)]
    for s0, s1 in zip(cut[:-1], cut[1:]):
        idx = np.arange(s0, s1); mm = mod[idx]
        if a0 >= 1200: inA, inW = mm >= a0, mm < w1
        else: inA, inW = (mm >= a0) & (mm < a1), (mm >= a1) & (mm < w1)
        if inA.sum() < 0.6 * (((a1 if a1 > a0 else a1 + 1440) - a0) // 5) or not inW.any(): continue
        A, W = idx[inA], idx[inW]
        out.append((B["h"][A].max(), B["l"][A].min(), int(W[0]), int(W[-1])))
    return out


def signals(B, rg, confirm, emaf):
    """-> list of (5m bar of entry, d, A high, A low, sweep extreme, window start bar, window end bar).
    EMA filters are checked on the signal candle; if it fails, that range gives no trade."""
    out = []
    for hi, lo, b0, b1 in rg:
        rng = hi - lo
        if rng <= 0: continue
        ext_hi, ext_lo = -np.inf, np.inf
        for j in range(b0, b1 + 1):
            h, l, c = B["h"][j], B["l"][j], B["c"][j]
            ext_hi = max(ext_hi, h) if h > hi else ext_hi
            ext_lo = min(ext_lo, l) if l < lo else ext_lo
            d = 0
            if ext_hi > hi and lo < c < hi: d, ext = -1, ext_hi
            elif ext_lo < lo and lo < c < hi: d, ext = 1, ext_lo
            if d == 0: continue
            if confirm == "deep" and (ext - hi if d == -1 else lo - ext) < 0.2 * rng: continue
            if confirm == "mss" and not ((c < B["l"][j - 1]) if d == -1 else (c > B["h"][j - 1])): continue
            if emaf == "trend200" and not ((c > B["e200"][j]) if d == 1 else (c < B["e200"][j])): break
            if emaf == "trendH1" and not ((c > B["h50"][j]) if d == 1 else (c < B["h50"][j])): break
            if emaf == "break20" and not ((c > B["e20"][j]) if d == 1 else (c < B["e20"][j])): break
            out.append((j, d, hi, lo, ext, b0, b1)); break              # one trade per range
    return out


def exit_trade(M, B, j, d, e, st, tp, tmax_bar, tmin):
    """minutes after the 5m entry bar: stop before target; out at the time limit or the window end. -> (R, exit minute)."""
    i0 = B["last"][j] + 1
    i1 = min(B["last"][tmax_bar] + 1, i0 + tmin, len(M["t"]))
    if i0 >= i1: return None
    H, L = M["h"][i0:i1], M["l"][i0:i1]
    ks = np.flatnonzero(L <= st if d == 1 else H >= st); kt = np.flatnonzero(H >= tp if d == 1 else L <= tp)
    ks = ks[0] if len(ks) else None; kt = kt[0] if len(kt) else None
    risk = abs(e - st)
    if ks is not None and (kt is None or ks <= kt): pts, x = st - e, i0 + ks
    elif kt is not None: pts, x = tp - e, i0 + kt
    else: pts, x = M["c"][i1 - 1] - e, i1 - 1
    return (pts * d - COST) / risk, x


def levels(d, e, hi, lo, ext, stop, tgt):
    st = ext - d * BUF if stop == "wick" else ext - d * (BUF + 0.1 * (hi - lo))
    if abs(e - st) < MIN_RISK: st = e - d * MIN_RISK
    r = abs(e - st)
    tp = {"mid": (hi + lo) / 2, "opp": hi if d == 1 else lo}.get(tgt)
    if tp is None: tp = e + d * float(tgt[:-1]) * r
    if d * (tp - e) <= 0: tp = e + d * 0.25 * r                         # target already passed -> a tiny one
    return st, tp


def run(M, B, sig, stop, tgt, tmin, rng=None):
    """-> [(entry minute t, R)] one position at a time. rng: the random control - for every real signal a random 5-min
    candle of the same window, a random direction, the same risk in dollars and the same target distance."""
    out, free = [], -1
    for j, d, hi, lo, ext, b0, b1 in sig:
        e = B["c"][j]; st, tp = levels(d, e, hi, lo, ext, stop, tgt)
        if rng is not None:
            risk, reward = abs(e - st), abs(tp - e)
            j = int(rng.integers(b0, b1)) if b1 > b0 else b0; d = int(rng.choice([-1, 1])); e = B["c"][j]
            st, tp = e - d * risk, e + d * reward
        if B["last"][j] <= free: continue
        x = exit_trade(M, B, j, d, e, st, tp, b1, tmin)
        if x: out.append((int(M["t"][B["last"][j]]), x[0])); free = x[1]
    return out


def year(tm):
    return np.asarray(tm, dtype=np.int64).__mul__(60).astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970


def stats(rows, y0, y1):
    if not rows: return 0, np.nan, np.nan, np.nan, np.nan, np.nan
    tm = np.array([x[0] for x in rows]); r = np.array([x[1] for x in rows]); y = year(tm); k = (y >= y0) & (y <= y1)
    r, dy = r[k], tm[k] // 1440
    if len(r) < 30: return len(r), np.nan, np.nan, np.nan, np.nan, np.nan
    df = pd.Series(r).groupby(dy).sum()
    eq = np.cumsum(r); dd = float((eq - np.maximum.accumulate(eq)).min())
    pf = r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9)
    return len(r), 100 * float((r > 0).mean()), float(r.mean()), float(pf), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df))), dd


def prop(rows, y0, y1, risk=1.0, target=8.0, maxdd=10.0, daily=5.0):
    """every Monday of [y0, y1] as a start: pass if +target% before -maxdd% total or -daily% in one day."""
    x = sorted((tm, r) for tm, r in rows if y0 <= year([tm])[0] <= y1)
    if not x: return np.nan, 0
    T = np.array([tm for tm, _ in x]); R = np.array([r for _, r in x])
    starts = sorted({int(t // 10080) for t in T}); res = []
    for w in starts:
        k = int(np.searchsorted(T, w * 10080)); eq, day, dpnl, out = 0.0, None, 0.0, None
        for q in range(k, len(T)):
            dd_ = T[q] // 1440
            if dd_ != day: day, dpnl = dd_, 0.0
            eq += R[q] * risk; dpnl += R[q] * risk
            if eq >= target: out = 1; break
            if eq <= -maxdd or dpnl <= -daily: out = 0; break
        if out is not None: res.append(out)
    return (100 * float(np.mean(res)) if res else np.nan), len(res)


if __name__ == "__main__":
    M = load(); B = five(M)
    print(f"gold 1-minute {pd.Timestamp(M['t'][0] * 60, unit='s').date()} .. {pd.Timestamp(M['t'][-1] * 60, unit='s').date()}, {len(B['t']):,} five-minute bars\n")
    print("                                              |       CHOOSE 2012-19             |        JUDGE 2020-26             | RANDOM 20-26")
    print(" range     confirm ema      stop  target time |    n  win%   avgR   PF    t       |    n  win%   avgR   PF    t       |  avgR    t")
    best = None
    for rname in RANGES:
        rg = ranges(B, rname)
        for confirm, emaf in itertools.product(CONFIRMS, EMAS):
            sig = signals(B, rg, confirm, emaf)
            for stop, tgt, tmin in itertools.product(STOPS, TGTS, TIMES):
                R = run(M, B, sig, stop, tgt, tmin)
                a, b = stats(R, 2012, 2019), stats(R, 2020, 2026)
                P = stats(run(M, B, sig, stop, tgt, tmin, rng=np.random.default_rng(7)), 2020, 2026)
                print(f" {rname:9} {confirm:7} {emaf:8} {stop:5} {tgt:6} {tmin:4} | {a[0]:5d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:4.2f} {a[4]:5.2f}   |"
                      f" {b[0]:5d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:4.2f} {b[4]:5.2f}   | {P[2]:+.3f} {P[4]:5.2f}", flush=True)
                if a[0] >= 200 and not np.isnan(a[4]) and (best is None or a[4] > best[0][4]):
                    best = (a, b, P, (rname, confirm, emaf, stop, tgt, tmin), R)
    if best is None: raise SystemExit("\nno version has 200 trades in 2012-19")
    a, b, P, key, R = best
    alive = b[4] >= 3.0 and b[2] > P[2]
    print(f"\nCHOSEN on 2012-19: range {key[0]}, confirm {key[1]}, ema {key[2]}, stop {key[3]}, target {key[4]}, time {key[5]}m (t {a[4]:.2f})")
    print(f"JUDGED on 2020-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, PF {b[3]:.2f}, t {b[4]:.2f}, max DD {b[5]:.1f}R | random {P[2]:+.3f}R")
    pr, n = prop(R, 2020, 2026)
    print(f"PROP (1% risk, +8% before -10% / -5% day), every week of 2020-26 as a start: passed {pr:.0f}% of {n} challenges")
    print("VERDICT: " + ("ALIVE - next step paper trading" if alive else "DEAD"))
