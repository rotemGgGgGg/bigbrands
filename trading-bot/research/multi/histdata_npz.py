"""HistData 1-minute zips -> the same .npz format as Databento (so research scripts can use it as a market).
HistData clock = EST WITHOUT daylight saving (UTC-5 all year); converted to real UTC here.

    python multi\\histdata_npz.py SPXUSD ES      (S&P 500 from the HistData zips in edge-data/histdata -> databento/ES.npz)

Download: https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/spxusd
every year 2012 -> now (one zip each, plus the months of this year), put them unchanged in edge-data/histdata/.
"""
import os, sys, glob, zipfile, io, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")


def convert(src, dst):
    zips = sorted(glob.glob(DATA + f"histdata/*{src}*.zip"))
    if not zips: raise SystemExit(f"no {src} zips in {DATA}histdata\\ - see the link at the top of this file")
    parts = []
    for zf in zips:
        with zipfile.ZipFile(zf) as z:
            n = [x for x in z.namelist() if x.endswith(".csv")][0]
            parts.append(pd.read_csv(io.BytesIO(z.read(n)), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"]))
    d = pd.concat(parts)
    utc = pd.to_datetime(d.t.astype(str), format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)     # EST (no DST) -> UTC
    t = utc.values.astype("datetime64[m]").astype(np.int64)
    k = np.argsort(t, kind="stable"); t = t[k]; keep = np.r_[True, np.diff(t) > 0]
    a = {c: d[c].values.astype(float)[k][keep] for c in "ohlc"}
    os.makedirs(DATA + "databento", exist_ok=True)
    np.savez_compressed(DATA + f"databento/{dst}.npz", t=t[keep], o=a["o"], h=a["h"], l=a["l"], c=a["c"], v=np.zeros(keep.sum()))
    first, last = pd.Timestamp(t[keep][0] * 60, unit="s"), pd.Timestamp(t[keep][-1] * 60, unit="s")
    print(f"{len(zips)} files, {keep.sum():,} minutes, {first.date()} .. {last.date()} -> {DATA}databento/{dst}.npz")


if __name__ == "__main__":
    convert(sys.argv[1] if len(sys.argv) > 1 else "SPXUSD", sys.argv[2] if len(sys.argv) > 2 else "ES")
