"""1-SECOND NQ bars around each BOT NQ trade (trades_fixed.csv): 10 minutes before to 10 minutes after his window.
His trades open and close inside one or two minutes; 1-minute bars cannot tell what happened first inside a minute
(the entry, the add, the exit). Seconds can. Prints the price first; downloads only with --yes.
Writes botnq/seconds_1s.csv: date, il (HH:MM:SS Israel time), o, h, l, c, v.

    python botnq\\fetch_seconds.py          (price only)
    python botnq\\fetch_seconds.py --yes    then:  git add botnq\\seconds_1s.csv  &  git commit -m "seconds"  &  git push
"""
import os, sys, io, csv, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "multi"))
import databento_nq as DB

H = os.path.dirname(os.path.abspath(__file__))
IL = lambda d: 2                                             # Israel = UTC+2 for every trade day (Nov-Dec)


def windows():
    out = []
    for r in csv.DictReader(open(os.path.join(H, "trades_fixed.csv"))):
        d = dt.date.fromisoformat(r["date"])
        a = dt.datetime.combine(d, dt.time.fromisoformat(r["t0"])) - dt.timedelta(hours=IL(d), minutes=10)
        b = dt.datetime.combine(d, dt.time.fromisoformat(r["t1"])) - dt.timedelta(hours=IL(d), minutes=-10)
        out.append((r["date"], a, b))
    return out


if __name__ == "__main__":
    W = windows()
    Q = dict(dataset="GLBX.MDP3", symbols="NQ.v.0", stype_in="continuous", schema="ohlcv-1s")
    cost = sum(float(DB.call("metadata.get_cost", {**Q, "start": a.isoformat(), "end": b.isoformat()}, timeout=120)) for _, a, b in W)
    print(f"{len(W)} windows of ~20 minutes, 1-second bars: ${cost:.2f}")
    if "--yes" not in sys.argv: sys.exit("price only - run again with --yes to download")
    out = ["date,il,o,h,l,c,v"]
    for day, a, b in W:
        raw = DB.call("timeseries.get_range", {**Q, "start": a.isoformat(), "end": b.isoformat(), "encoding": "csv",
                                               "pretty_px": "true", "pretty_ts": "false", "map_symbols": "false", "compression": "none"})
        for r in csv.DictReader(io.StringIO(raw.decode())):
            t = dt.datetime(1970, 1, 1) + dt.timedelta(seconds=int(r["ts_event"]) // 1_000_000_000, hours=2)
            out.append(f"{day},{t:%H:%M:%S},{float(r['open']):.2f},{float(r['high']):.2f},{float(r['low']):.2f},{float(r['close']):.2f},{int(float(r['volume']))}")
        print(day, a.strftime("%H:%M"), "UTC ok", flush=True)
    f = os.path.join(H, "seconds_1s.csv"); open(f, "w").write("\n".join(out) + "\n"); print(f"{len(out) - 1} seconds -> {f}")
