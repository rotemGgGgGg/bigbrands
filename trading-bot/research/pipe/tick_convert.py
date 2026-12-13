"""NinjaTrader tick export (.txt) -> a compact .npz the pipeline reads. Reads the file in chunks, so a big export is fine.
NT8 export lines look like:  20260105 093000 1230000;21450.25;3      (date time fraction;price;volume)
    python pipe\\tick_convert.py C:\\Users\\User\\edge-data\\ticks --delete
    (a folder: converts every .txt in it; --delete removes each .txt once its clock check passes)
    -> MNQ_03-26_Last.npz next to it: t = ns since 1970 UTC, p = price, v = volume.  Then you can delete the .txt.
--tz  the time zone the export was written in (NinjaTrader uses the zone set in Tools > Options > General). Default
      UTC (checked on MNQ 03-26: NT8 exports in UTC). The script prints where the busiest 30 minutes fall in New York time: it must be 09:30 or 10:00.
      If not, run again with the right --tz (e.g. --tz America/New_York)."""
import sys, os, numpy as np, pandas as pd
args = [a for a in sys.argv[1:] if not a.startswith("--")]
tz = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--tz=")), None)
if "--tz" in sys.argv: tz = sys.argv[sys.argv.index("--tz") + 1]; args = [a for a in args if a != tz]
tz = tz or "UTC"
if not args: sys.exit(__doc__)
def convert(src):
    dst = os.path.splitext(src)[0] + ".npz"
    first = open(src, encoding="utf-8", errors="replace").readline().strip(); nf = first.count(";") + 1
    print(f"first line: {first}  ({nf} fields)")
    # NT8 writes 3 fields (time;price;volume) or 5 (time;last;bid;ask;volume): price = field 2, volume = the last field
    T, P, V, B, A = [], [], [], [], []
    for ch in pd.read_csv(src, sep=";", header=None, usecols=sorted({0, 1, nf - 1} | ({2, 3} if nf >= 5 else set())), names=list(range(nf)), dtype={0: str}, chunksize=5_000_000):
        ch = ch.rename(columns={0: "ts", 1: "p", nf - 1: "v"})
        ts = pd.to_datetime(ch.ts.str.slice(0, 15), format="%Y%m%d %H%M%S") + pd.to_timedelta(ch.ts.str.slice(16).str.ljust(7, "0").astype("int64") * 100, unit="ns")
        ts = ts.dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")
        ok = ts.notna().values
        T.append(ts.values[ok].astype("int64")); P.append(ch.p.values[ok].astype("float64")); V.append(ch.v.values[ok].astype("int32"))
        if nf >= 5: B.append(ch[2].values[ok].astype("float64")); A.append(ch[3].values[ok].astype("float64"))   # bid, ask at the trade
        print(f"  {sum(len(x) for x in T):,} ticks ...", flush=True)
    t = np.concatenate(T); p = np.concatenate(P); v = np.concatenate(V)
    if B:
        b = np.concatenate(B); a = np.concatenate(A); np.savez_compressed(dst, t=t, p=p, v=v, b=b, a=a)
        sp = a - b; print(f"bid/ask kept: spread median {np.median(sp):.2f}, at the bid {np.mean(p <= b):.0%}, at the ask {np.mean(p >= a):.0%}")
    else: np.savez_compressed(dst, t=t, p=p, v=v)
    ny = pd.to_datetime(t, utc=True).tz_convert("America/New_York")
    slot = pd.Series(v, index=(ny.hour * 60 + ny.minute) // 30 * 30).groupby(level=0).sum().sort_values(ascending=False)
    top = [f"{m // 60:02d}:{m % 60:02d}" for m in slot.index[:3]]
    print(f"\n{len(t):,} ticks | {ny[0]:%Y-%m-%d %H:%M} -> {ny[-1]:%Y-%m-%d %H:%M} New York | price {p.min():,.2f} - {p.max():,.2f}")
    print(f"busiest 30 minutes (New York): {', '.join(top)}  <- should start with 09:30 or 10:00")
    print(f"saved {dst} ({os.path.getsize(dst) / 1e6:,.0f} MB). Send these lines back.")

    if "--delete" in sys.argv and top[0] in ("09:30", "10:00"): os.remove(src); print(f"deleted {src}")


srcs = [os.path.join(args[0], f) for f in sorted(os.listdir(args[0])) if f.endswith(".txt")] if os.path.isdir(args[0]) else [args[0]]
if not srcs: print(f"no .txt file in {args[0]} - the export is not finished or went to another folder (find it: where /r C:\\Users\\User *.Last.txt)")
for f in srcs: print(f"\n=== {f}"); convert(f)
