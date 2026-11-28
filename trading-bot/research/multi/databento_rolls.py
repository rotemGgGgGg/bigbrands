"""The real NQ roll gaps, so research can back-adjust like TradingView's B-ADJ chart.

NQ.v.0 (our 1-minute data) is the front contract by volume with NO contract id, so a roll looks like any other gap.
This downloads 1-hour bars of EVERY NQ outright contract (parent symbol NQ.FUT) but only in the roll windows
(day 1-22 of Mar / Jun / Sep / Dec), finds the session where NQ.v.0 switches contract (its 16:59 close matches the
new contract's 16:00-17:00 hourly close), and stores the gap = new contract - old contract at 17:00 the day before.

    python multi/databento_rolls.py            # prints the price, downloads nothing
    python multi/databento_rolls.py --yes      # downloads and writes $EDGE_DATA/databento/NQ_rolls.json

Output: {"2026-09-11": 251.25, ...}  session date of the first session on the new contract -> gap in points.
"""
import os, sys, io, csv, json, re, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import databento_nq as DB

SYM = DB.SYM
FIRST = int(DB._arg("--from", 2016))
OUTRIGHT = re.compile(rf"^{SYM}[HMUZ]\d{{1,2}}$")


def windows():
    today = dt.date.today()
    for y in range(FIRST, today.year + 1):
        for m in (3, 6, 9, 12):
            a, b = dt.date(y, m, 1), min(dt.date(y, m, 23), today)
            if a < today: yield a.isoformat(), b.isoformat()


Q = dict(dataset="GLBX.MDP3", symbols=f"{SYM}.FUT", stype_in="parent", schema="ohlcv-1h")


def hourly(a, b):
    raw = DB.call("timeseries.get_range", {**Q, "start": a, "end": b, "encoding": "csv", "pretty_px": "true",
                                           "pretty_ts": "false", "map_symbols": "true", "compression": "none"})
    rows = [(int(r["ts_event"]) // 1_000_000_000, r["symbol"], float(r["close"]))
            for r in csv.DictReader(io.StringIO(raw.decode())) if OUTRIGHT.match(r.get("symbol", ""))]
    df = pd.DataFrame(rows, columns=["ts", "sym", "c"])
    df["t"] = pd.to_datetime(df.ts, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    return df[df.t.dt.hour == 16]                                    # the 16:00-17:00 bar: close = price at 17:00


def find_rolls(W, v0, hourly_fn):
    """W = windows, v0 = NQ.v.0 16:59 close per calendar day, hourly_fn(a, b) -> DataFrame t, sym, c (16:00 bars)."""
    gaps = {}
    for a, b in W:
        H = hourly_fn(a, b)
        if H.empty: continue
        H = H.assign(day=H.t.dt.normalize()); P = H.pivot_table(index="day", columns="sym", values="c", aggfunc="last")
        follow = {}
        for d, row in P.iterrows():
            if d not in v0.index: continue
            x = (row.dropna() - v0[d]).abs()
            if len(x) and x.min() <= 1.0: follow[d] = x.idxmin()
        days = sorted(follow)
        for d0, d1 in zip(days, days[1:]):
            old, new = follow[d0], follow[d1]
            if old != new and pd.notna(P.at[d0, old]) and pd.notna(P.at[d0, new]):
                gaps[str(d1.date())] = round(float(P.at[d0, new] - P.at[d0, old]), 2)
                print(f"roll {d1.date()}: {old} -> {new}, gap {gaps[str(d1.date())]:+.2f}", flush=True)
    return gaps


if __name__ == "__main__":
    W = list(windows())
    if "--yes" not in sys.argv:
        total = sum(float(DB.call("metadata.get_cost", {**Q, "start": a, "end": b}, timeout=120)) for a, b in W)
        print(f"{len(W)} roll windows {W[0][0]} .. {W[-1][1]}: TOTAL ${total:.4f} (charged to your Databento credits). Run again with --yes.")
        sys.exit(0)
    z = np.load(DB.OUT + f"{SYM}.npz")
    t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    v0 = pd.Series(z["c"], index=t)
    v0 = v0[(v0.index.hour == 16) & (v0.index.minute == 59)]         # NQ.v.0 close at 16:59 per day
    v0.index = v0.index.normalize()
    gaps = find_rolls(W, v0, hourly)
    json.dump(gaps, open(DB.OUT + f"{SYM}_rolls.json", "w"), indent=1)
    print(f"done: {len(gaps)} rolls -> {DB.OUT}{SYM}_rolls.json")
