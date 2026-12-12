"""SHANGHAI - does gold lean up while China buys? The time map (NY clock) flagged gold at 20:30 New York on all three periods
(+0.56 bp t 3.0 | +0.31 t 0.9 | +2.57 t 2.1). 20:30 NY is ~09:30 Beijing in winter - the Shanghai Gold Exchange morning
session opens at 09:00 Beijing. China has no daylight saving, so on the NY clock the slot moves an hour twice a year,
which smears it: this measures on the BEIJING clock.
1) Map: gold return per 30-minute Beijing slot 07:00-16:00, on 2018-2023 / 2024-2025 / the Chrysos year (mean bp, t, up %).
2) Trade: long MGC from Beijing time A to B (A in 08:30 / 09:00 / 09:30, B in 10:00 / 11:30 / 15:30), every Beijing
   weekday, costs as data.py (MGC: 0.3 slippage + $1.24). Null: the same hold length started at a random Beijing hour
   (outside 07:00-16:00), 200 times -> 95th percentile of the best variant's t (family-wise).
Data: the HistData XAUUSD spot file (data.py GOLD) - spot as a proxy for GC/MGC.
    python pipe\\shanghai.py      -> pipe\\out\\shanghai.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import DATA, MK
PER = dict(find=("2018-01-01", "2023-12-31"), judge=("2024-01-01", "2025-12-11"), chrysos=("2025-12-12", "2026-12-31"))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def tst(x): x = np.asarray(x, float); return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else 0.0


def main():
    z = np.load(DATA + MK["GOLD"]["path"]); m = MK["GOLD"]
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("Asia/Shanghai").tz_localize(None)
    px = pd.Series(z["c"], index=t); px = px[px.index >= pd.Timestamp("2017-12-01")]
    px = px[~px.index.duplicated()]
    say(f"SHANGHAI | gold spot 1-min {px.index[0].date()} -> {px.index[-1].date()} | Beijing clock")
    # 1) map: 30-min slot returns
    r30 = px.resample("30min").last().dropna(); ret = (r30.pct_change() * 1e4).dropna()
    ret = ret[ret.index.dayofweek < 5]
    say("\n## 30-minute slots, Beijing time (label = slot end) | find: mean bp, t, up% | judge | chrysos")
    for hm in pd.date_range("2000-01-01 07:30", "2000-01-01 16:00", freq="30min").strftime("%H:%M"):
        x = ret[ret.index.strftime("%H:%M") == hm]; cells = []
        for p, (a, b) in PER.items():
            y = x[(x.index >= a) & (x.index <= b)]; cells.append(f"{y.mean():+6.2f} t {tst(y):+5.1f} up {100 * (y > 0).mean():3.0f}%")
        say(f"  {hm} | " + " | ".join(cells))
    # 2) trade: long from A to B each Beijing weekday
    m1 = px.resample("1min").last().ffill()
    def hold(a, b, days):
        out = []
        for d in days:
            pa, pb = m1.get(d + pd.Timedelta(a)), m1.get(d + pd.Timedelta(b))
            if pa is None or pb is None or np.isnan(pa) or np.isnan(pb): continue
            out.append((d, (pb - pa - m["slip"]) * m["pv"] - m["comm"]))
        return out
    days = pd.DatetimeIndex(sorted(set(m1.index.normalize()))); days = days[days.dayofweek < 5]
    grid = list(itertools.product(("08:30", "09:00", "09:30"), ("10:00", "11:30", "15:30")))
    say("\n## long MGC from A to B (Beijing), 1 micro, after costs | find | judge | chrysos")
    res, best = {}, None
    for A, B in grid:
        tr = hold(A + ":00", B + ":00", days); s = pd.Series([u for _, u in tr], index=[d for d, _ in tr]); res[(A, B)] = s
        cells = []
        for p, (a, b) in PER.items():
            y = s[(s.index >= a) & (s.index <= b)]; cells.append(f"n {len(y):4d} ${y.sum():>7,.0f} t {tst(y):+5.2f} win {100 * (y > 0).mean():3.0f}%")
        say(f"  {A} -> {B} | " + " | ".join(cells))
        f = s[(s.index >= PER['find'][0]) & (s.index <= PER['find'][1])]
        if best is None or tst(f) > best[0]: best = (tst(f), A, B)
    # null: random start hours outside the window, same hold lengths, best of the grid each time
    rng = np.random.default_rng(4); nulls = []
    for _ in range(200):
        tb = -9.0
        for A, B in grid:
            L = pd.Timedelta(B + ":00") - pd.Timedelta(A + ":00")
            st0 = pd.Timedelta(hours=int(rng.choice([17, 18, 19, 20, 21, 22, 23, 0, 1, 2, 3, 4])))
            sub = days[(days >= PER["find"][0]) & (days <= PER["find"][1])]
            tr = hold(str(st0), str(st0 + L), sub)
            tb = max(tb, tst([u for _, u in tr]))
        nulls.append(tb)
    bar = float(np.percentile(nulls, 95))
    say(f"\nnull (random start hours, best of the 9 each time): 95% t = {bar:.2f} | best real on find: {best[1]} -> {best[2]} t {best[0]:+.2f}"
        f" -> {'PASSES stage 1 - look at judge and the Chrysos year' if best[0] > bar else 'does not beat random hours'}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", "shanghai.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
