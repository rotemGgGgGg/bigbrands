"""NQ 1-minute bars for the BOT NQ days after our main data ends (27.11.2026 -> today), straight from Databento.
Prints the price first; downloads only with --yes. Writes botnq/recent_1m.csv in the same columns as nov_1m.csv
(date = New York trading date, ny, il, o, h, l, c, v) for 04:00-16:00 New York.

    python botnq\\fetch_recent.py              (price only)
    python botnq\\fetch_recent.py --all [--symbol ES] [--yes]   every hour -> recent_all_1m[_ES].csv (eliav_match.py)
    python botnq\\fetch_recent.py --yes        then:  git add botnq\\recent_1m.csv  &  git commit -m "recent bars"  &  git push
"""
import os, sys, io, csv, json, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "multi"))
import databento_nq as DB                                   # reuses its key handling and retries (key from DATABENTO_API_KEY)

START = "2026-11-27"
SYM = sys.argv[sys.argv.index("--symbol") + 1].upper() if "--symbol" in sys.argv else "NQ"
ALL = "--all" in sys.argv          # every hour (for eliav_match.py): botnq/recent_all_1m[_ES].csv, date = trading date

if __name__ == "__main__":
    END = sys.argv[sys.argv.index("--end") + 1] if "--end" in sys.argv else None   # e.g. --end 2026-12-02T21:00
    try:                                                            # the latest minute Databento has (not "today")
        if END: raise ValueError
        rng = json.loads(DB.call("metadata.get_dataset_range", {"dataset": "GLBX.MDP3"}, timeout=60))
        END = rng.get("end") or rng.get("end_date")
    except (SystemExit, ValueError):
        END = END or (dt.date.today() - dt.timedelta(days=1)).isoformat()  # fallback: safely inside the available range
    Q = dict(dataset="GLBX.MDP3", symbols=f"{SYM}.v.0", stype_in="continuous", schema="ohlcv-1m", start=START, end=END)
    c = float(DB.call("metadata.get_cost", Q, timeout=120))
    print(f"{SYM} 1-minute {START} -> {END}: ${c:.2f}")
    if "--yes" not in sys.argv: sys.exit("price only - run again with --yes to download")
    raw = DB.call("timeseries.get_range", {**Q, "encoding": "csv", "pretty_px": "true", "pretty_ts": "false",
                                           "map_symbols": "false", "compression": "none"})
    out = ["date,ny,il,o,h,l,c,v"]
    for r in csv.DictReader(io.StringIO(raw.decode())):
        utc = dt.datetime(1970, 1, 1) + dt.timedelta(seconds=int(r["ts_event"]) // 1_000_000_000)
        ny, il = utc - dt.timedelta(hours=5), utc + dt.timedelta(hours=2)        # Dec: EST (UTC-5), Israel (UTC+2)
        if not ALL and not (4 <= ny.hour < 16): continue
        td = (ny + dt.timedelta(hours=6)).date() if ALL else ny.date()           # --all: the trading date (18:00 starts the next one)
        out.append(f"{td},{ny:%H:%M},{il:%H:%M},{float(r['open']):.2f},{float(r['high']):.2f},{float(r['low']):.2f},"
                   f"{float(r['close']):.2f},{int(float(r['volume']))}")
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), ("recent_all_1m" if ALL else "recent_1m") + ("" if SYM == "NQ" else f"_{SYM}") + ".csv")
    open(f, "w").write("\n".join(out) + "\n"); print(f"{len(out) - 1} bars -> {f}")
