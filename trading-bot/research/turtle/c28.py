"""C28 - classic Donchian / Turtle breakout, EXACTLY as shown in the reel (hooper.algo.fxx), no tuning.

Rules (daily bars):
  1. Channel: at each closed bar, the highest high and lowest low of the PRIOR 20 bars (the breakout bar excluded).
  2. Signal: the bar CLOSES above the channel high -> long, below the channel low -> short. Wicks don't count.
  3. Entry: market order -> the next bar's open. Stop = 3 x ATR(14) (Wilder) from the entry. R = that distance.
     Risk 1% of equity per trade. One position at a time per market (signals while in a trade are ignored).
  4. No profit target. Once price has reached +1R, the stop locks at break-even and a 2 x ATR trail ratchets behind the
     best price (only tightens). Exit only on the stop (a gap through it fills at the open).
Markets: whatever is on this computer - NQ (Databento, back-adjusted), Dukascopy FX / gold / index CFDs, and BTC / ETH
(Binance public daily candles: python turtle\\fetch_crypto.py). Costs: NQ 1 pt, the others their round-trip bps, crypto 0.1%.
Judged: per market and as a 1%-each portfolio; 2012-19 vs 2020-26 (no parameter was chosen, so both are out of sample);
NULL = 200 synthetic histories with the same daily bars in shuffled order (same volatility, no trend persistence).
Trend following is alive on a market only if it beats its shuffled twins (p <= 0.05).

    python turtle\\c28.py
"""
import os, sys, math, glob, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, os.path.join(H, "..", "multi"))
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
N_CH, N_ATR, K_STOP, K_TRAIL, RISK, NNULL = 20, 14, 3.0, 2.0, 0.01, 200
DUKA = {"USDJPY": 1.0, "EURUSD": 0.8, "GBPUSD": 1.0, "AUDUSD": 1.2, "USDCAD": 1.2, "EURJPY": 1.5, "XAUUSD": 1.6, "XAGUSD": 3.0,
        "USATECHIDXUSD": 1.3, "USA500IDXUSD": 1.3, "DEUIDXEUR": 1.3, "LIGHTCMDUSD": 4.0}           # round-trip bps


def atr(h, l, c, n=N_ATR):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.full(len(c), np.nan); out[n - 1] = tr[:n].mean()
    for i in range(n, len(c)): out[i] = out[i - 1] + (tr[i] - out[i - 1]) / n
    return out


def simulate(o, h, l, c, cost_frac):
    """-> list of (signal index, entry index, exit index, d, R after cost, open_at_end)."""
    A = atr(h, l, c); n = len(c); out = []; i = N_CH
    while i < n - 1:
        hi, lo = h[i - N_CH:i].max(), l[i - N_CH:i].min()
        d = 1 if c[i] > hi else -1 if c[i] < lo else 0
        if d == 0 or not np.isfinite(A[i]): i += 1; continue
        j = i + 1; e = o[j]; R = K_STOP * A[i]; st = e - d * R; best = e; x = None; k = j
        for k in range(j, n):
            if d > 0:
                if o[k] <= st and k > j: x = o[k]; break
                if l[k] <= st: x = st; break
                best = max(best, h[k])
            else:
                if o[k] >= st and k > j: x = o[k]; break
                if h[k] >= st: x = st; break
                best = min(best, l[k])
            if d * (best - e) >= R:                                   # +1R reached: break-even, then the 2 ATR trail
                tr = best - d * K_TRAIL * A[k]
                st = max(st, e, tr) if d > 0 else min(st, e, tr)
        opened = x is None
        if opened: x = c[n - 1]; k = n - 1
        out.append((i, j, k, d, (d * (x - e) - cost_frac * e) / R, opened))
        i = k                                                         # the exit bar's close can signal the next trade
    return out


# ------------------------------------------------------------------------------------------------ data
def daily_from_minutes(t, o, h, l, c, tz="America/New_York", roll_hour=17):
    """1-minute bars -> daily bars of the 17:00 New York trading day (FX / CFD convention)."""
    idx = pd.to_datetime(t * 60, unit="s", utc=True).tz_convert(tz).tz_localize(None)
    day = (idx + pd.Timedelta(hours=24 - roll_hour)).normalize()
    df = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}, index=idx).assign(day=day)
    g = df.groupby("day").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
    g = g[(g.index.weekday < 5) & (g.n >= 300)]
    return g[["o", "h", "l", "c"]]


def load_nq():
    import dfr_zones as DZ, tb_pda as TB
    S = DZ.load(); TB.prep(S); G = np.array([s["G"] for s in S]); adj = G[-1] - G           # back-adjust to the last contract
    rows = [(s["d"], float(s["o"][0]) + a, float(s["h"].max()) + a, float(s["l"].min()) + a, float(s["c"][-1]) + a) for s, a in zip(S, adj)]
    return pd.DataFrame(rows, columns=["d", "o", "h", "l", "c"]).set_index("d"), None


def markets():
    M = {}
    if os.path.exists(DATA + "databento/NQ.npz"):
        df, _ = load_nq(); M["NQ"] = (df, 1.0 / df.c.values)                            # 1 point per round trip
    for s, bp in DUKA.items():
        f = DATA + f"duka/{s}.npz"
        if os.path.exists(f):
            z = np.load(f); M[s] = (daily_from_minutes(z["t"], z["o"], z["h"], z["l"], z["c"]), bp / 1e4)
    for f in sorted(glob.glob(DATA + "crypto/*_1d.csv")):
        s = os.path.basename(f).split("_")[0]; d = pd.read_csv(f, parse_dates=["d"]).set_index("d")
        M[s] = (d[["o", "h", "l", "c"]], 0.001)                                          # 0.05% per side
    return M


# ------------------------------------------------------------------------------------------------ judging
def stats(R, years=None):
    R = np.asarray(R, float)
    if len(R) < 5: return dict(n=len(R))
    w, l = R[R > 0], R[R <= 0]
    eq = np.cumprod(1 + RISK * R); dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    out = dict(n=len(R), win=100 * len(w) / len(R), avg=R.mean(), payoff=w.mean() / -l.mean() if len(w) and len(l) and l.mean() < 0 else np.nan,
               pf=w.sum() / -l.sum() if l.sum() < 0 else np.nan, t=R.mean() / R.std(ddof=1) * math.sqrt(len(R)) if R.std() > 0 else np.nan,
               best=R.max(), dd=100 * dd, mult=eq[-1])
    if years: out["cagr"] = 100 * (eq[-1] ** (1 / years) - 1)
    return out


def shuffled(df, rng):
    """same daily bars (as ratios to the previous close) in random order: volatility kept, trends destroyed."""
    o, h, l, c = (df[k].values for k in "ohlc"); pc = np.r_[c[0], c[:-1]]
    r = np.c_[o / pc, h / pc, l / pc, c / pc][1:]; r = r[rng.permutation(len(r))]
    cc = c[0] * np.cumprod(r[:, 3]); pcc = np.r_[c[0], cc[:-1]]
    return pcc * r[:, 0], pcc * r[:, 1], pcc * r[:, 2], cc


def run_market(name, df, cost, nnull=NNULL):
    o, h, l, c = (df[k].values.astype(float) for k in "ohlc"); d = df.index
    cf = cost if np.isscalar(cost) else float(np.median(cost))
    T = simulate(o, h, l, c, cf)
    R = np.array([t[4] for t in T]); ex = pd.DatetimeIndex([d[t[2]] for t in T]); yrs = (d[-1] - d[0]).days / 365.25
    rng = np.random.default_rng(7); null = []
    for _ in range(nnull):
        so, sh, sl, sc = shuffled(df, rng); null.append(np.mean([t[4] for t in simulate(so, sh, sl, sc, cf)] or [0]))
    p = (np.sum(np.array(null) >= R.mean()) + 1) / (nnull + 1) if len(R) else np.nan
    yr = pd.Series(R, index=ex).groupby(ex.year).sum()
    return dict(name=name, all=stats(R, yrs), is_=stats(R[ex.year <= 2019]), oos=stats(R[ex.year >= 2020]), p=p, null_mean=float(np.mean(null)),
                years=yr, trades=pd.DataFrame({"exit": ex, "R": R}), span=f"{d[0].date()}..{d[-1].date()}")


def fmt(s):
    if s.get("n", 0) < 5: return f"{s.get('n', 0):4d} trades"
    return f"{s['n']:4d} tr  win {s['win']:4.1f}%  {s['avg']:+.3f}R  payoff {s['payoff']:4.2f}  PF {s['pf']:4.2f}  t {s['t']:5.2f}"


if __name__ == "__main__":
    M = markets()
    if not M: raise SystemExit("no data found under EDGE_DATA (NQ Databento, duka/*.npz or crypto/*_1d.csv)")
    print(f"C28 Donchian 20 / stop 3 ATR / BE at +1R then 2 ATR trail, 1% risk. Markets: {', '.join(M)}. {NNULL} shuffled twins each.\n")
    res = []
    for name, (df, cost) in M.items():
        r = run_market(name, df, cost); res.append(r); a = r["all"]
        print(f"{name:14} {r['span']}  {fmt(a)}  | CAGR {a.get('cagr', float('nan')):5.1f}%  maxDD {a.get('dd', float('nan')):6.1f}%  best {a.get('best', float('nan')):5.1f}R")
        print(f"{'':14} 2012-19: {fmt(r['is_'])}   2020-26: {fmt(r['oos'])}   shuffled twins {r['null_mean']:+.3f}R -> p {r['p']:.3f}", flush=True)
    T = pd.concat([r["trades"] for r in res]).sort_values("exit")
    first, last = T.exit.min(), T.exit.max(); yrs = (last - first).days / 365.25
    P = stats(T.R.values, yrs)
    print(f"\nPORTFOLIO (1% per trade, every market): {fmt(P)} | CAGR {P['cagr']:.1f}%  maxDD {P['dd']:.1f}%  x{P['mult']:.2f} over {yrs:.1f} years")
    print("per year (R): " + "  ".join(f"{y}:{v:+.1f}" for y, v in T.groupby(T.exit.dt.year).R.sum().items()))
    alive = [r["name"] for r in res if r["p"] <= 0.05 and r["all"].get("avg", -1) > 0]
    print("\nTrend persistence beats its shuffled twins (p <= 0.05) on: " + (", ".join(alive) or "none"))
