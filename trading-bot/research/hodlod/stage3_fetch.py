"""Stage 3 forward data: NQ 1-minute (Databento GLBX.MDP3, NQ.v.0 - the same series as NQ.npz) from 25 Nov 2026 to the
latest minute Databento has, merged into $EDGE_DATA/databento/NQ_forward.npz (t = UTC epoch minutes, like NQ.npz).
Only new bars are downloaded (from 2 days before the last bar already saved). Prints the price first; downloads only
with --yes, and never above $3. The key comes from DATABENTO_API_KEY (set in your own terminal; never paste it anywhere).

    python hodlod\\stage3_fetch.py          price only
    python hodlod\\stage3_fetch.py --yes    download and merge
This file only fetches data; the rules live in stage3_forward.py (hash-locked)."""
import os, sys, io, csv, datetime as dt
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "multi"))
import databento_nq as DB                                   # key handling and retries

F = DB.OUT + "NQ_forward.npz"
FIRST = dt.datetime(2026, 11, 25)
MAX_USD = 3.0

if __name__ == "__main__":
    old = dict(np.load(F)) if os.path.exists(F) else None
    start = FIRST if old is None or not len(old["t"]) else dt.datetime(1970, 1, 1) + dt.timedelta(minutes=int(old["t"].max())) - dt.timedelta(days=2)
    # the end of the request = yesterday (UTC). Asking Databento for its latest minute (metadata.get_dataset_range) does
    # not answer on this API path, and an end past what it has is refused, so yesterday is the safe end.
    end = (dt.datetime.utcnow().date() - dt.timedelta(days=1)).isoformat()
    Q = dict(dataset="GLBX.MDP3", symbols="NQ.v.0", stype_in="continuous", schema="ohlcv-1m", start=start.strftime("%Y-%m-%dT%H:%M"), end=end)
    cost = float(DB.call("metadata.get_cost", Q, timeout=120))
    print(f"NQ 1-minute {Q['start']} -> {end}: ${cost:.2f}")
    if cost > MAX_USD: sys.exit(f"above ${MAX_USD:.0f} - not downloading")
    if "--yes" not in sys.argv: sys.exit("price only - run again with --yes to download")
    raw = DB.call("timeseries.get_range", {**Q, "encoding": "csv", "pretty_px": "true", "pretty_ts": "false",
                                           "map_symbols": "false", "compression": "none"})
    rows = [(int(r["ts_event"]) // 60_000_000_000, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), float(r["volume"]))
            for r in csv.DictReader(io.StringIO(raw.decode()))]
    new = np.array(rows, float).reshape(-1, 6)
    if old is not None:
        prev = np.c_[old["t"], old["o"], old["h"], old["l"], old["c"], old["v"]]
        new = np.r_[prev, new]
    # keep the LAST copy of each minute (the fresh download wins), sorted by time
    t = new[:, 0].astype(np.int64); _, keep = np.unique(t[::-1], return_index=True); new = new[::-1][keep]
    os.makedirs(DB.OUT, exist_ok=True)
    np.savez_compressed(F, t=new[:, 0].astype(np.int64), o=new[:, 1], h=new[:, 2], l=new[:, 3], c=new[:, 4], v=new[:, 5])
    last = dt.datetime(1970, 1, 1) + dt.timedelta(minutes=int(new[:, 0].max()))
    print(f"{len(rows)} bars downloaded; {len(new)} in {F}; last bar {last:%Y-%m-%d %H:%M} UTC")
