"""HistData.com 1-minute bars -> $EDGE_DATA/duka/<SYM>.npz (the same format as multi/duka.py), for when Dukascopy's
datafeed cannot be reached. Uses the `histdata` package (pip install histdata) to download the yearly zips (and the
months of the current year) into $EDGE_DATA/histdata/, unchanged; zips already there are not downloaded again.
HistData's clock is EST WITHOUT daylight saving (UTC-5 all year); converted to UTC here. Prices are BID.

    pip install histdata
    python trading-bot\\research\\multi\\histdata_fetch.py XAUUSD GBPUSD SPXUSD
SPXUSD is also saved as USA500IDXUSD.npz (the name fxgold.py reads).
"""
import os, sys, glob, io, zipfile, time, datetime as dt
import numpy as np

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
HD, OUT = DATA + "histdata/", DATA + "duka/"
ALIAS = {"SPXUSD": "USA500IDXUSD", "GRXEUR": "DEUIDXEUR"}  # GRXEUR = DAX
Y0 = 2012

def have(sym, year, month=None):
    pat = f"*{sym}*M1{year}{month:02d}*.zip" if month else f"*{sym}*M1_{year}.zip"
    return glob.glob(HD + pat) or glob.glob(HD + pat.upper())

def fetch(sym):
    try:
        from histdata import download_hist_data as dl
        from histdata.api import Platform as P, TimeFrame as TF
    except ImportError:
        sys.exit("pip install histdata   (then run this again)")
    today = dt.date.today(); jobs = [(y, None) for y in range(Y0, today.year)] + [(today.year, m) for m in range(1, today.month + 1)]
    for y, m in jobs:
        if have(sym, y, m): continue
        for k in range(3):
            try:
                kw = dict(year=str(y), pair=sym.lower(), platform=P.GENERIC_ASCII, time_frame=TF.ONE_MINUTE, output_directory=HD)
                if m: kw["month"] = str(m)
                print(sym, y, m or "", "->", dl(**kw), flush=True); break
            except Exception as e:
                msg = repr(e)[:160]
                if m and k == 2: print(sym, y, m, "not available yet:", msg, flush=True)
                elif k == 2: print(sym, y, "FAILED:", msg, flush=True)
                time.sleep(3 * (k + 1))

def convert(sym):
    rows = []
    for z in sorted(set(glob.glob(HD + f"*{sym}*M1*.zip") + glob.glob(HD + f"*{sym.lower()}*M1*.zip"))):
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if not n.lower().endswith(".csv"): continue
                a = np.genfromtxt(io.TextIOWrapper(f.open(n), encoding="ascii", errors="ignore"), delimiter=";", dtype=None, encoding=None,
                                  converters={0: lambda s: int(dt.datetime.strptime(s.strip(), "%Y%m%d %H%M%S").replace(tzinfo=dt.timezone.utc).timestamp() // 60) + 300})
                if a.size: rows.append(np.array([[r[0], r[1], r[2], r[3], r[4]] for r in np.atleast_1d(a)], float))
    if not rows: return f"{sym}: no zips in {HD}"
    a = np.concatenate(rows); a = a[np.argsort(a[:, 0], kind="stable")]; a = a[np.r_[True, np.diff(a[:, 0]) > 0]]
    os.makedirs(OUT, exist_ok=True); name = ALIAS.get(sym, sym)
    np.savez_compressed(OUT + name + ".npz", t=a[:, 0].astype(np.int64), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], v=np.zeros(len(a)))
    first = dt.datetime.fromtimestamp(a[0, 0] * 60, dt.timezone.utc); last = dt.datetime.fromtimestamp(a[-1, 0] * 60, dt.timezone.utc)
    return f"{name}.npz: {len(a):,} minutes, {first:%Y-%m-%d} .. {last:%Y-%m-%d}"

if __name__ == "__main__":
    os.makedirs(HD, exist_ok=True)
    for s in (sys.argv[1:] or ["XAUUSD", "GBPUSD", "SPXUSD"]):
        s = s.upper(); fetch(s); print(convert(s), flush=True)
