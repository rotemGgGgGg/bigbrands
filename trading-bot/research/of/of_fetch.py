"""NQ ORDER FLOW from Databento trades (GLBX.MDP3, NQ.v.0): every trade with its aggressor side, aggregated per minute.
Plan and hypotheses (fixed before any data): of/PLAN.md. The key is read from DATABENTO_API_KEY (your own terminal only).

    python of\\of_fetch.py                     price of 2018 -> today, per year (downloads nothing)
    python of\\of_fetch.py --from 2024          price from 2024
    python of\\of_fetch.py --pilot              price of ONE month (2025-03), then --pilot --yes downloads it
    python of\\of_fetch.py --from 2024 --yes    download month by month (resumable), raw trades are not kept

Output: $EDGE_DATA/databento/of/NQ_of_<YYYY>_<MM>.npz with one row per minute that traded:
  t (UTC epoch minute) | buy (contracts, buyer aggressed) | sell | n (trades) | lbuy / lsell (lots >= 10) | o / c (first /
  last trade price). At the end it prints corr(minute delta, minute price change): it must be clearly positive,
  otherwise the side letters are the other way round and the script says so.
"""
import os, sys, base64, ssl, datetime as dt, urllib.request, urllib.parse
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "multi"))
import databento_nq as DB

OUT = os.path.join(DB.DATA, "databento", "of", "")
Q = dict(dataset="GLBX.MDP3", symbols="NQ.v.0", stype_in="continuous", schema="trades")
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def months(y0):
    d, end = dt.date(y0, 1, 1), dt.date.today().replace(day=1)
    while d <= end:
        n = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1); yield d, min(n, dt.date.today()); d = n


def stream(a, b):
    key = os.environ.get("DATABENTO_API_KEY")
    if not key: sys.exit("Set DATABENTO_API_KEY first (in this terminal):  set DATABENTO_API_KEY=db-...   (Windows cmd)")
    p = {**Q, "start": a.isoformat(), "end": b.isoformat(), "encoding": "csv", "pretty_px": "true", "pretty_ts": "false",
         "map_symbols": "false", "compression": "none"}
    req = urllib.request.Request(DB.API + "timeseries.get_range", data=urllib.parse.urlencode(p).encode(), method="POST",
                                 headers={"Authorization": "Basic " + base64.b64encode((key + ":").encode()).decode(), "User-Agent": "edge-lab-research/1.0"})
    return urllib.request.urlopen(req, context=DB.CTX, timeout=3600)


def aggregate(src):
    parts = []
    for ch in pd.read_csv(src, usecols=["ts_event", "side", "price", "size"], chunksize=2_000_000, dtype={"side": "category"}):
        m = (ch["ts_event"].astype(np.int64) // 60_000_000_000).values; s = ch["side"].astype(str).values
        z = ch["size"].values.astype(float); px = ch["price"].values.astype(float); big = z >= 10
        f = pd.DataFrame({"t": m, "buy": np.where(s == "B", z, 0.0), "sell": np.where(s == "A", z, 0.0), "n": 1,
                          "lbuy": np.where((s == "B") & big, z, 0.0), "lsell": np.where((s == "A") & big, z, 0.0), "o": px, "c": px})
        parts.append(f.groupby("t").agg(buy=("buy", "sum"), sell=("sell", "sum"), n=("n", "sum"), lbuy=("lbuy", "sum"),
                                        lsell=("lsell", "sum"), o=("o", "first"), c=("c", "last")))
    if not parts: return None
    g = pd.concat(parts); return g.groupby(level=0).agg(dict(buy="sum", sell="sum", n="sum", lbuy="sum", lsell="sum", o="first", c="last"))


if __name__ == "__main__":
    pilot = "--pilot" in sys.argv
    span = [(dt.date(2025, 3, 1), dt.date(2025, 4, 1))] if pilot else list(months(int(arg("--from", 2018))))
    if "--yes" not in sys.argv:
        tot, by = 0.0, {}
        for a, b in span:
            c = float(DB.call("metadata.get_cost", {**Q, "start": a.isoformat(), "end": b.isoformat()}, timeout=120)); tot += c
            by[a.year] = by.get(a.year, 0.0) + c
        for y, c in by.items(): print(f"{y}: ${c:,.2f}")
        print(f"TOTAL: ${tot:,.2f} for {len(span)} month(s) of NQ trades (charged to your Databento credits). Add --yes to download.")
        sys.exit(0)
    os.makedirs(OUT, exist_ok=True); chk = []
    for a, b in span:
        f = OUT + f"NQ_of_{a:%Y_%m}.npz"
        if os.path.exists(f) and b < dt.date.today().replace(day=1): print(a, "already here"); continue
        g = aggregate(stream(a, b))
        if g is None: print(a, "no trades"); continue
        np.savez_compressed(f, t=g.index.values.astype(np.int64), **{k: g[k].values for k in g.columns})
        d = (g["buy"] - g["sell"]).values; r = (g["c"] - g["o"]).values; cc = float(np.corrcoef(d, r)[0, 1]); chk.append(cc)
        print(f"{a:%Y-%m}: {len(g):,} minutes | {int(g['n'].sum()):,} trades | corr(delta, move) {cc:+.2f}", flush=True)
    if chk:
        m = float(np.mean(chk))
        print(f"side check: mean corr {m:+.2f} -> " + ("OK (B = buyer aggressed)" if m > 0.2 else "SIDE LETTERS LOOK REVERSED or empty - tell Claude before any research"))
