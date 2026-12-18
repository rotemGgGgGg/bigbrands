"""BOOK 2 - the seven strategies from the "book of modest strategies" video (transcript in book2/README.md), rebuilt from
his descriptions with FIXED settings (he does not publish his; ours are set here before any run and never tuned), then
put through our gates. Run once:   python book2\\strange7.py   -> book2\\RESULTS.md

Data: $EDGE_DATA/duka/XAUUSD.npz and USDJPY.npz (Dukascopy 1-minute, UTC; if USDJPY is missing, databento/6J.npz -
CME yen futures - inverted) and databento/NQ.npz. New York time.
Costs per round trip (price units): gold 0.35, USDJPY 0.015, NQ 0.87. Swaps are NOT modelled (he lost strategies to them):
every overnight hold is flagged. Results are in R (1R = the initial stop distance), cost included.
Periods: choose 2012-2019 · confirm 2020-2023 · holdout 2024-2026.

S1 Gold volatility breakout, S2 the same on USDJPY - long only, three timeframes (15m, 1h, 4h) as one strategy:
   band = EMA(close, 20) + 2 x ATR(20) on that timeframe; a close above the band -> buy the next bar's open; stop 1.5 ATR,
   target 4.5 ATR (3 : 1), exit after 5 days at most. One position per timeframe.
S3 Asia-London breakout (USDJPY, gold, NQ) - long only: Asia range 19:00-02:00 NY; 02:00-08:00 a buy stop one tick above
   the range high; stop = the range's middle; exit 12:00 NY. One trade a day.
S4 New York opening momentum (NQ): at 10:00, m = 10:00 price - 09:30 open, ATR = 14-day RTH range. Trade in m's
   direction only if 0.30 <= |m| / ATR <= 0.70 (strong but not stretched); stop 0.25 ATR; flat 15:55.
S5 Dip buyer (NQ daily RTH): a day whose return is <= -1.5 x the 20-day standard deviation -> buy the next 09:30 open,
   sell at the close of the 3rd day, no stop. 1R = 1.5 x the 20-day standard deviation of the price.
S6 Gold front-runner, S7 USDJPY front-runner (and NQ, reported): 15-minute swing highs / lows (2 bars each side) at least
   32 bars (8 hours) old and untouched - an obvious level - each used once. When a bar closes within 0.5 ATR(15m, 20) of the level, a stop order 0.15 ATR BEFORE the
   level, in the direction of the level (buy below a high, sell above a low), valid 4 bars; stop 1 ATR, target 2 ATR,
   exit after 24 bars (6 hours).
Controls for each: COIN = the same entries with a fair-coin side (exact expectation; long-only ones get their mirror),
   RANDOM = the same exits on the same number of random entry bars, same side (drift baseline for long-only).
PASS: mean R > 0 in all three periods, t >= 2.5 over all, and >= +0.10R above both controls."""
import os, sys, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
H = os.path.dirname(os.path.abspath(__file__))
COST = {"XAUUSD": 0.35, "USDJPY": 0.015, "NQ": 0.87}
PERS = [("2012-19", 2012, 2019), ("2020-23", 2020, 2023), ("2024-26", 2024, 2100)]
OUT = []


def say(x=""): print(x, flush=True); OUT.append(x)


def load(mk):
    p = DATA + ("databento/NQ.npz" if mk == "NQ" else f"duka/{mk}.npz")
    inv = False
    if mk == "USDJPY" and not os.path.exists(p) and os.path.exists(DATA + "databento/USDJPY.npz"):
        p = DATA + "databento/USDJPY.npz"                       # HistData zips converted by multi/histdata_npz.py
    if mk == "USDJPY" and not os.path.exists(p) and os.path.exists(DATA + "databento/6J.npz"):
        p, inv = DATA + "databento/6J.npz", True               # CME yen futures (USD per JPY), inverted to USDJPY
    z = np.load(p)
    t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k].astype(float) for k in "ohlc"}, index=t)
    if inv:
        df = pd.DataFrame({"o": 1 / df.o, "h": 1 / df.l, "l": 1 / df.h, "c": 1 / df.c}, index=df.index)   # 1/x swaps high and low
        print("USDJPY from Databento 6J (inverted)", flush=True)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df[df.index >= "2011-10-01"]


def bars(df, tf):
    return df.resample(tf, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


def atr(b, n=20):
    pc = b.c.shift(1)
    tr = np.maximum(b.h - b.l, np.maximum((b.h - pc).abs(), (b.l - pc).abs()))
    return tr.rolling(n).mean()


def walk(H_, L_, C_, i0, side, e, st, tg, n_max):
    """bars i0.. ; stop first when both are hit in a bar; returns (gross R, bars held)"""
    R = abs(e - st)
    for k in range(i0, min(i0 + n_max, len(H_))):
        if (side == 1 and L_[k] <= st) or (side == -1 and H_[k] >= st): return -1.0, k - i0 + 1
        if tg is not None and ((side == 1 and H_[k] >= tg) or (side == -1 and L_[k] <= tg)): return abs(tg - e) / R, k - i0 + 1
    k = min(i0 + n_max, len(H_)) - 1
    return side * (C_[k] - e) / R, k - i0 + 1


def per_of(ts):
    y = ts.year
    for i, (_, a, b) in enumerate(PERS):
        if a <= y <= b: return i
    return -1


# ------------------------------------------------------------------ strategies -> list of dicts (t, side, R, coin R, overnight)
def s_volbreak(df, mk):
    out = []
    for tf, nmax in (("15min", 5 * 96), ("1h", 5 * 24), ("4h", 5 * 6)):
        b = bars(df, tf); a = atr(b).values; ema = b.c.ewm(span=20, adjust=False).mean().values
        O_, H_, L_, C_ = (b[k].values for k in "ohlc"); idx = b.index; busy = -1
        for i in range(21, len(b) - 1):
            if i <= busy or not np.isfinite(a[i]): continue
            if C_[i] > ema[i] + 2 * a[i] and C_[i - 1] <= ema[i - 1] + 2 * a[i - 1]:
                e = O_[i + 1]; d = 1.5 * a[i]; c = COST[mk] / d
                r, n = walk(H_, L_, C_, i + 1, 1, e, e - d, e + 3 * d, nmax)
                rm, _ = walk(H_, L_, C_, i + 1, -1, e, e + d, e - 3 * d, nmax)
                out.append(dict(t=idx[i + 1], tf=tf, R=r - c, mirror=rm - c, held=n, bar=i + 1, b=b, d=d, nmax=nmax))
                busy = i + n
    return out


def s_asia_london(df, mk):
    out = []; ix = df.index.values; Hh, Ll, Cc = df.h.values, df.l.values, df.c.values
    tick = 0.01 if mk == "XAUUSD" else 0.001 if mk == "USDJPY" else 0.25
    for day in pd.DatetimeIndex(np.unique(df.index.normalize())):
        pos = lambda ts: np.searchsorted(ix, np.datetime64(ts))
        a0, a1 = pos(day - pd.Timedelta(hours=5)), pos(day + pd.Timedelta(hours=2))
        if a1 - a0 < 200: continue
        hi, lo = Hh[a0:a1].max(), Ll[a0:a1].min(); mid = (hi + lo) / 2
        if hi - lo <= 0: continue
        w0, w8, w12 = a1, pos(day + pd.Timedelta(hours=8)), pos(day + pd.Timedelta(hours=12))
        if w12 - w0 < 100: continue
        hit = np.flatnonzero(Hh[w0:w8] >= hi + tick)
        if not len(hit): continue
        k0 = w0 + hit[0]; e = hi + tick; d = e - mid
        r, _ = walk(Hh[k0:w12], Ll[k0:w12], Cc[k0:w12], 0, 1, e, mid, None, w12 - k0)
        rm, _ = walk(Hh[k0:w12], Ll[k0:w12], Cc[k0:w12], 0, -1, e, e + d, None, w12 - k0)
        out.append(dict(t=pd.Timestamp(ix[k0]), R=r - COST[mk] / d, mirror=rm - COST[mk] / d, held=0))
    return out


def s_ny_momentum(df):
    out = []; rng = []
    for day, g in df.groupby(df.index.normalize()):
        rth = g.between_time("09:30", "15:59")
        if len(rth) < 300: continue
        A = np.mean(rng[-14:]) if len(rng) >= 14 else np.nan; rng.append(rth.h.max() - rth.l.min())
        if not np.isfinite(A): continue
        o, at10 = rth.o.iloc[0], rth[rth.index < day + pd.Timedelta(hours=10)]
        if len(at10) < 25: continue
        e = at10.c.iloc[-1]; m = e - o
        if not (0.30 <= abs(m) / A <= 0.70): continue
        side = 1 if m > 0 else -1; d = 0.25 * A
        w = rth[(rth.index >= day + pd.Timedelta(hours=10)) & (rth.index < day + pd.Timedelta(hours=15, minutes=55))]
        r, _ = walk(w.h.values, w.l.values, w.c.values, 0, side, e, e - side * d, None, len(w))
        rm, _ = walk(w.h.values, w.l.values, w.c.values, 0, -side, e, e + side * d, None, len(w))
        out.append(dict(t=day + pd.Timedelta(hours=10), R=r - COST["NQ"] / d, mirror=rm - COST["NQ"] / d, held=0))
    return out


def s_dip(df):
    rth = df.between_time("09:30", "15:59")
    d = rth.groupby(rth.index.normalize()).agg(o=("o", "first"), c=("c", "last"), n=("c", "size"))
    d = d[d.n >= 300]
    ret = d.c.pct_change(); sd = ret.rolling(20).std().shift(1)
    out = []
    for i in range(21, len(d) - 3):
        if ret.iloc[i] <= -1.5 * sd.iloc[i]:
            e, x = d.o.iloc[i + 1], d.c.iloc[i + 3]; R1 = 1.5 * sd.iloc[i] * d.c.iloc[i]
            r = (x - e) / R1 - COST["NQ"] / R1
            out.append(dict(t=d.index[i + 1], R=r, mirror=-(x - e) / R1 - COST["NQ"] / R1, held=3))
    return out


def s_front(df, mk):
    b = bars(df, "15min"); a = atr(b).values; O_, H_, L_, C_ = (b[k].values for k in "ohlc"); idx = b.index
    out = []; levels = []; busy = -1
    for i in range(4, len(b) - 30):
        j = i - 2                                                   # a swing confirmed two bars later
        if H_[j] > max(H_[j - 2:j].max(), H_[j + 1:j + 3].max()): levels.append([H_[j], j, 1])
        if L_[j] < min(L_[j - 2:j].min(), L_[j + 1:j + 3].min()): levels.append([L_[j], j, -1])
        levels = [lv for lv in levels if not ((lv[2] == 1 and H_[i] >= lv[0]) or (lv[2] == -1 and L_[i] <= lv[0]))]
        if i <= busy or not np.isfinite(a[i]): continue
        for lv, j0, kind in levels:
            if i - j0 < 32: continue
            dist = (lv - C_[i]) * kind
            if not (0 < dist <= 0.5 * a[i]): continue
            side = kind; trig = lv - kind * 0.15 * a[i]
            for k in range(i + 1, i + 5):
                if (side == 1 and H_[k] >= trig) or (side == -1 and L_[k] <= trig):
                    d = a[i]; c = COST[mk] / d
                    r, n = walk(H_, L_, C_, k, side, trig, trig - side * d, trig + side * 2 * d, 24)
                    rm, _ = walk(H_, L_, C_, k, -side, trig, trig + side * d, trig - side * 2 * d, 24)
                    out.append(dict(t=idx[k], R=r - c, mirror=rm - c, held=n)); busy = k + n
                    break
            levels = [x for x in levels if x[1] != j0 or x[2] != kind]          # each level is used once
            break
    return out


def random_twin(tr, rng):
    """same exits on random entry bars of the same strategy's bar series (vol-break only), same side (long)"""
    out = []
    for x in tr:
        b = x["b"]; i = int(rng.integers(21, len(b) - x["nmax"] - 2))
        O_, H_, L_, C_ = (b[k].values for k in "ohlc"); e = O_[i]; d = x["d"]
        r, _ = walk(H_, L_, C_, i, 1, e, e - d, e + 3 * d, x["nmax"]); out.append(r)
    return np.array(out)


def report(name, tr, rnd=None, long_only=False):
    if not tr: say(f"## {name}\nno trades\n"); return False
    R = np.array([x["R"] for x in tr]); M = np.array([x["mirror"] for x in tr]); P = np.array([per_of(x["t"]) for x in tr])
    keep = P >= 0; R, M, P = R[keep], M[keep], P[keep]
    coin = (R + M) / 2
    yrs = (max(x["t"] for x in tr) - min(x["t"] for x in tr)).days / 365.25
    t_ = R.mean() / R.std(ddof=1) * np.sqrt(len(R)) if len(R) > 1 else 0
    cum = np.cumsum(R); dd = (cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min()
    w, l = R[R > 0], R[R <= 0]
    say(f"## {name}")
    say(f"trades {len(R)} ({len(R) / max(yrs, 1e-9):.0f} a year) | win {100 * (R > 0).mean():.1f}% | avg win {w.mean():+.2f}R avg loss {l.mean():+.2f}R | "
        f"mean {R.mean():+.3f}R t {t_:+.2f} | PF {w.sum() / -l.sum() if l.sum() < 0 else float('inf'):.2f} | max DD {dd:.1f}R | total {R.sum():+.1f}R")
    say("| | " + " | ".join(p for p, _, _ in PERS) + " | all |"); say("|---|---|---|---|---|")
    say("| strategy | " + " | ".join(f"{R[P == p].mean():+.3f} (n {(P == p).sum()})" if (P == p).any() else "-" for p in range(3)) + f" | {R.mean():+.3f} |")
    say(f"| {'mirror side (coin baseline)' if long_only else 'coin side'} | " + " | ".join(f"{coin[P == p].mean():+.3f}" if (P == p).any() else "-" for p in range(3)) + f" | {coin.mean():+.3f} |")
    rmean = None
    if rnd is not None and len(rnd):
        rmean = rnd.mean(); say(f"| random entries, same exits | | | | {rmean:+.3f} |")
    ok = all((P == p).any() and R[P == p].mean() > 0 for p in range(3)) and t_ >= 2.5 and R.mean() - coin.mean() >= 0.10 and (rmean is None or R.mean() - rmean >= 0.10)
    held = [x.get("held", 0) for x in tr]
    say(f"\n**{'PASS' if ok else 'FAIL'}**" + ("  · holds overnight: swaps not modelled" if any(h and h > 96 for h in held) or "Dip" in name else ""))
    say(); return ok


def main():
    rng = np.random.default_rng(7)
    say("# Book 2 — the seven strategies from the video, rebuilt with fixed rules and tested (run once)"); say()
    res = {}
    mk_data = {}
    for mk in ("XAUUSD", "USDJPY", "NQ"):
        try: mk_data[mk] = load(mk); print(f"loaded {mk}: {mk_data[mk].index[0].date()} -> {mk_data[mk].index[-1].date()}", flush=True)
        except FileNotFoundError: say(f"(no data for {mk})")
    for mk, nm in (("XAUUSD", "S1 Gold volatility breakout (15m+1h+4h, long)"), ("USDJPY", "S2 USDJPY volatility breakout (15m+1h+4h, long)")):
        if mk in mk_data:
            tr = s_volbreak(mk_data[mk], mk); rnd = random_twin(tr, rng) - np.array([COST[mk] / x["d"] for x in tr])
            res[nm] = report(nm, tr, rnd, long_only=True)
    for mk in ("USDJPY", "XAUUSD", "NQ"):
        if mk in mk_data: res[f"S3 Asia-London {mk}"] = report(f"S3 Asia-London breakout {mk} (long)", s_asia_london(mk_data[mk], mk), long_only=True)
    if "NQ" in mk_data:
        res["S4"] = report("S4 NY opening momentum (NQ)", s_ny_momentum(mk_data["NQ"]))
        res["S5"] = report("S5 Dip buyer (NQ daily)", s_dip(mk_data["NQ"]), long_only=True)
    for mk, nm in (("XAUUSD", "S6 Gold front-runner"), ("USDJPY", "S7 USDJPY front-runner"), ("NQ", "S6/7 on NQ (extra)")):
        if mk in mk_data: res[nm] = report(nm, s_front(mk_data[mk], mk))
    say("## סיכום")
    for k, v in res.items(): say(f"- {k}: {'עבר' if v else 'נכשל'}")
    open(os.path.join(H, "RESULTS.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
