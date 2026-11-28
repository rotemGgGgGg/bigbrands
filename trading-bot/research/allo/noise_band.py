"""Noise Band (intraday momentum, Zarattini-Aziz-Barbon 2024 "Beat the Market") on NQ 1-minute, 2011-2026.

Band for day D at minute t after 09:30:  sigma(t) = mean over the last N sessions of |close(t)/open - 1|
  upper = max(open, prev close) * (1 + k*sigma(t)),  lower = min(open, prev close) * (1 - k*sigma(t))   (gap-adjusted)
Decisions only at checkpoints (every 30 min from 10:00): close above upper -> long, below lower -> short.
Two stop models:
  paper : trailing stop = max(upper, VWAP) for longs / min(lower, VWAP) for shorts, checked at checkpoints
  allo  : fixed stop = entry -/+ m * band deviation (open*k*sigma), m = 0.25 long / 1.5 short (his settings), checked at checkpoints
Flat at 15:45. Re-entry allowed at a later checkpoint. Cost 1 NQ point per round trip.
Settings chosen in advance (his inputs); the split 2011-2019 / 2020-2026 is reported, nothing is tuned.

    python allo/noise_band.py
"""
import os, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
N, K, COST, PT = 14, 1.0, 1.0, 20.0
EXIT = 375                                           # minute index of 15:45 (09:30 + 375)


def days():
    z = np.load(DATA + "databento/NQ.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({k: z[k] for k in "ohlcv"}, index=t)
    m = df.index.hour * 60 + df.index.minute; r = df[(m >= 570) & (m < 960)]
    out = []
    for d, g in r.groupby(r.index.normalize()):
        if len(g) < 300 or d.weekday() >= 5: continue
        g = g.reindex(pd.date_range(d + pd.Timedelta(minutes=570), periods=390, freq="1min"))
        g["c"] = g.c.ffill().bfill()
        for k in "ohl": g[k] = g[k].fillna(g.c)
        g["v"] = g.v.fillna(0)
        out.append((d, g.o.values, g.h.values, g.l.values, g.c.values, g.v.values))
    return out


def run(D, model, cost=COST, side=0, allow=None, start=0):
    res = []
    for i in range(max(N + 1, start), len(D)):
        d, o, h, l, c, v = D[i]; op = o[0]; pc = D[i - 1][4][-1]
        moves = np.array([np.abs(D[j][4] / D[j][1][0] - 1) for j in range(i - N, i)])
        sig = moves.mean(0)
        up = max(op, pc) * (1 + K * sig); lo = min(op, pc) * (1 - K * sig); dev = op * K * sig
        tp = (h + l + c) / 3; vw = np.cumsum(tp * v) / np.maximum(np.cumsum(v), 1)
        pos = 0; entry = 0.0; stop = 0.0; pnl = 0.0; trades = 0
        for t in range(30, EXIT + 1, 30):                       # 10:00, 10:30, ..., 15:30 (and 15:45 exit below)
            px = c[t - 1]
            if pos:                                             # stop check at the checkpoint
                if model == "paper": stop = max(up[t - 1], vw[t - 1]) if pos == 1 else min(lo[t - 1], vw[t - 1])
                if (pos == 1 and px <= stop) or (pos == -1 and px >= stop):
                    pnl += pos * (px - entry) - cost; pos = 0
            if not pos and t <= EXIT - 15:
                want = 1 if (px > up[t - 1] and side >= 0) else (-1 if (px < lo[t - 1] and side <= 0) else 0)
                if want and (allow is None or allow(i, t, want)): pos, entry = want, px
                if pos:
                    trades += 1
                    if model == "allo": stop = entry - 0.25 * dev[t - 1] if pos == 1 else entry + 1.5 * dev[t - 1]
        if pos: pnl += pos * (c[EXIT - 1] - entry) - cost
        res.append((d, pnl, trades, op))
    return pd.DataFrame(res, columns=["d", "pts", "n", "open"]).set_index("d")


def report(r, name):
    print(f"\n{name}")
    print(" period      days  trades   avg $/day  Sharpe   t    win days")
    for a, b in ((2011, 2019), (2020, 2026), (2011, 2026)):
        x = r[(r.index.year >= a) & (r.index.year <= b)]; p = x.pts * PT
        sh = p.mean() / p.std() * np.sqrt(252) if p.std() > 0 else np.nan
        t = p.mean() / p.std() * np.sqrt(len(p)) if p.std() > 0 else np.nan
        print(f" {a}-{b}  {len(x):5d}  {int(x.n.sum()):6d}  {p.mean():9.0f}  {sh:6.2f}  {t:5.2f}  {100 * (p > 0).mean():5.1f}%")
    print(" by year ($ per NQ): " + "  ".join(f"{y}:{r[r.index.year == y].pts.sum() * PT / 1000:+.0f}k" for y in sorted(set(r.index.year))))


def robust(D, model):
    print(f"\nROBUSTNESS - {model}")
    for name, kw in (("cost 1 pt", {}), ("cost 2 pt", {"cost": 2.0}), ("cost 3 pt", {"cost": 3.0}),
                     ("longs only", {"side": 1}), ("shorts only", {"side": -1})):
        r = run(D, model, **kw); pct = r.pts / r.open * 100                # daily return in % of NQ (1 contract, unlevered)
        eq = (r.pts * PT).cumsum(); dd = (eq - eq.cummax()).min()
        post = r[r.index >= "2024-06-01"]; pp = post.pts / post.open
        line = f"  {name:12} %/day {pct.mean():+.4f}  Sharpe {pct.mean() / pct.std() * np.sqrt(252):5.2f}  t {pct.mean() / pct.std() * np.sqrt(len(pct)):5.2f}"
        line += f"  maxDD ${dd / 1000:6.1f}k  | after publication (Jun 2024+): Sharpe {pp.mean() / pp.std() * np.sqrt(252):5.2f}, {len(post)} days"
        print(line)
    r = run(D, model); pct = r.pts / r.open * 100
    print("  by year, % of NQ per year: " + "  ".join(f"{y}:{pct[pct.index.year == y].sum():+.1f}%" for y in sorted(set(r.index.year))))


if __name__ == "__main__":
    D = days(); print(f"{len(D)} RTH days {D[0][0].date()} .. {D[-1][0].date()}", flush=True)
    report(run(D, "paper"), "PAPER rules (trailing stop max(band, VWAP))")
    report(run(D, "allo"), "ALLO settings (fixed stop 0.25 long / 1.5 short x band deviation)")
    robust(D, "paper"); robust(D, "allo")
