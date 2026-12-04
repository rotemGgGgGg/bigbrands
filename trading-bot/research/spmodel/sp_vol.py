"""SP / ACE model v8 (backtest/sp_v8.py, rules unchanged) on Databento NQ 1-minute WITH REAL VOLUME, 2011-2026.
The first test (run_sp.py) used a CFD with no volume, so the value area came from time-at-price (TPO). Here the same
engine runs twice on the same Databento bars: VOL = real traded volume, TPO = every 1-minute bar counts 1 (the old proxy)
- so the difference is the volume alone.
Configs: A = London 00:00-06:00 NY (spec), B = London 02:00-09:30 NY (the user's indicator window).
Every trade is also re-resolved on the 1-minute bars (fill = first minute through the price; in that minute only the stop
counts; then stop first if both; flat 14:00) - the 5-minute bar cannot tell stop-vs-target inside one bar.
Reports by period (2011-19 / 2020-22 / 2023-24 / 2025-26 and the YouTuber's window Nov 2025 - Oct 2026): trades,
win %, profit factor, avg R, t. Saves the trades (DATA/sp_vol_trades_<cfg>_<mode>.csv) for the AI-filter step.
    python spmodel\\sp_vol.py     (~15-40 min)  -> spmodel\\sp_vol_results.txt
"""
import os, sys, math, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "../../backtest"))
import sp_v8 as v
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
NY = "America/New_York"
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def minutes():
    z = np.load(DATA + "databento/NQ.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert(NY)
    m = pd.DataFrame({k: z[k].astype(float) for k in "ohlcv"}, index=t); m = m[~m.index.duplicated()].sort_index()
    return m


def walk(m, seed):
    """placebo: every day's 1-minute closes replaced by a random walk with that day's 1-minute volatility (4 sub-steps a
    minute for honest highs / lows), real volume kept - the same engine on prices with no structure at all"""
    rng = np.random.default_rng(seed); day = m.index.normalize(); out = []
    for d, g in m.groupby(day):
        sd = np.nanstd(np.diff(g.c.values)) / 2.0 or 0.25; n = len(g)
        x = g.c.values[0] + np.cumsum(rng.normal(0, sd, (n, 4)).ravel()).reshape(n, 4); o = np.r_[g.c.values[0], x[:-1, 3]]
        out.append(pd.DataFrame({"o": o, "h": np.maximum(x.max(1), o), "l": np.minimum(x.min(1), o), "c": x[:, 3], "v": g.v.values}, index=g.index))
    return pd.concat(out)


def bars5(m, mode):
    vol = m.v if mode == "VOL" else pd.Series(1.0, index=m.index)
    d = pd.DataFrame({"o": m.o, "h": m.h, "l": m.l, "c": m.c, "v": vol})
    b = d.resample("5min", label="left", closed="left").agg(open=("o", "first"), high=("h", "max"), low=("l", "min"),
                                                           close=("c", "last"), volume=("v", "sum")).dropna()
    return b


def resolve(tr, m, opt=False):
    idx = m.index; Hh, Ll, Cc = m.h.values, m.l.values, m.c.values; out = []
    for r in tr.itertuples():
        et = r.entry_time; s = idx.searchsorted(et); e = idx.searchsorted(et.normalize() + pd.Timedelta(hours=14))
        dn = 1 if str(r.side).upper().startswith("L") else -1; j = s
        while j < e and not (Ll[j] <= r.fill <= Hh[j]): j += 1
        if j >= e: out.append(np.nan); continue
        risk = abs(r.fill - r.stop); res = None
        if risk <= 0: out.append(np.nan); continue
        for i in range(j, e):
            if (Ll[i] <= r.stop) if dn == 1 else (Hh[i] >= r.stop): res = -1.0; break
            if (i > j or opt) and ((Hh[i] >= r.target) if dn == 1 else (Ll[i] <= r.target)): res = abs(r.target - r.fill) / risk; break
        out.append(res if res is not None else dn * (Cc[e - 1] - r.fill) / risk)
    return np.array(out)


def stats(r):
    r = r[~np.isnan(r)]; n = len(r)
    if n < 5: return f"n {n:4d}"
    w, l = r[r > 0], r[r < 0]; pf = w.sum() / -l.sum() if len(l) else np.inf
    t = r.mean() / (r.std(ddof=1) / math.sqrt(n)) if r.std() > 0 else 0
    return f"n {n:4d}  win {np.mean(r > 0):5.1%}  PF {pf:4.2f}  avg {r.mean():+.3f}R  t {t:+5.2f}"


if __name__ == "__main__":
    m = minutes(); say(f"Databento NQ 1-min {m.index[0]:%Y-%m-%d} .. {m.index[-1]:%Y-%m-%d} ({len(m):,} minutes)")
    cfgs = {"A London 00:00-06:00": v.Params(check=False),
            "B London 02:00-09:30": v.Params(check=False, ldn_start=120, ldn_end=570, ldn_min_bars=75)}
    periods = [("2011-19", "2011-01-01", "2020-01-01"), ("2020-22", "2020-01-01", "2023-01-01"), ("2023-24", "2023-01-01", "2025-01-01"),
               ("2025-26", "2025-01-01", "2027-01-01"), ("his window Nov25-Oct26", "2025-11-01", "2026-11-01")]
    mw = walk(m, 7)
    for mode in ("VOL", "TPO", "WALK"):
        mm = mw if mode == "WALK" else m
        b = bars5(mm, "VOL" if mode == "WALK" else mode)
        say(f"\n######## {dict(VOL='REAL PRICES, value area from REAL VOLUME', TPO='REAL PRICES, value area from TIME AT PRICE (old proxy)', WALK='PLACEBO: random-walk prices (real daily volatility + volume)')[mode]} - 5-min bars {len(b):,}")
        for name, p in cfgs.items():
            res = v.run(b, p); tr = pd.DataFrame(res.trades)
            if tr.empty: say(f"   {name}: no trades"); continue
            tr["entry_time"] = pd.to_datetime(tr.entry_time, utc=True).dt.tz_convert(NY)
            tr["r1"] = resolve(tr, mm); tr["r1o"] = resolve(tr, mm, True); tr.to_csv(DATA + f"sp_vol_trades_{name[0]}_{mode}.csv", index=False)
            say(f"\n   {name}  ({len(tr)} trades)  1-min re-resolved: conservative (stop only in the fill minute) | optimistic (target too)")
            for lab, a, z in periods:
                x = tr[(tr.entry_time >= pd.Timestamp(a, tz=NY)) & (tr.entry_time < pd.Timestamp(z, tz=NY))]
                say(f"      {lab:24} {stats(x.r1.values):52} | {stats(x.r1o.values)}")
            if "scenario" in tr:
                for sc in sorted(tr.scenario.dropna().unique()):
                    x = tr[(tr.scenario == sc) & (tr.entry_time >= pd.Timestamp('2020-01-01', tz=NY))]
                    say(f"      S{int(sc)} 2020-26              {stats(x.r1.values):52} | {stats(x.r1o.values)}")
    say("\nThe YouTuber's TradingView strategy shows win 46.78%, PF 1.60 (his chart); his manual sheet claims 70-75%.")
    say("The engine is judged against the PLACEBO block: real VOL must beat WALK clearly, period by period.\nThe truth sits between the conservative and optimistic columns.\nRead: VOL vs TPO = what real volume changes. A real edge: 1-min avg R > 0 with t >= 2 in 2023-24 AND 2025-26, and not negative 2011-19.")
    open(os.path.join(H, "sp_vol_results.txt"), "w").write("\n".join(OUT) + "\n")
