"""Find the date of a chart screenshot from its prices (trader decoding: screenshots without dates).
Give a few prices you can read on the chart and the New York time window they happened in; every day in the NQ data is
scored by how close its 1-minute bars come to them.

    python decode\\finddate.py --low 23614.25@09:45-10:00 --high 23705@10:00-10:10 --at 23670.25@10:06-10:08

  --low  P@HH:MM-HH:MM   the lowest low in that window should be P
  --high P@HH:MM-HH:MM   the highest high in that window should be P
  --at   P@HH:MM-HH:MM   the price traded through P inside that window
  --tol  points          how far off a price may be (default 4)
Data: $EDGE_DATA/databento/NQ.npz plus NQ_forward.npz if it exists (hodlod/stage3_fetch.py). Note: TradingView's NQ1!
and Databento's NQ.v.0 can be on different contracts for a few days around a roll."""
import os, sys, argparse, numpy as np, pandas as pd

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "databento")


def parse(s):
    p, w = s.split("@"); a, b = w.split("-")
    hm = lambda x: int(x.split(":")[0]) * 60 + int(x.split(":")[1])
    return float(p), hm(a), hm(b)


def main():
    ap = argparse.ArgumentParser()
    for k in ("--low", "--high", "--at"): ap.add_argument(k, action="append", default=[])
    ap.add_argument("--tol", type=float, default=4.0); ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--show", help="YYYY-MM-DD: print that day's 1-minute bars 09:28-10:15 New York, to compare with the chart")
    a = ap.parse_args()
    z = dict(np.load(os.path.join(DATA, "NQ.npz")))
    fw = os.path.join(DATA, "NQ_forward.npz")
    if os.path.exists(fw):
        f = dict(np.load(fw)); z = {k: np.r_[z[k], f[k]] for k in ("t", "o", "h", "l", "c")}
    t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({"h": z["h"], "l": z["l"]}, index=t); df = df[~df.index.duplicated(keep="last")].sort_index()
    df["d"] = df.index.normalize(); df["m"] = df.index.hour * 60 + df.index.minute
    if a.show:
        g = df[df.d == pd.Timestamp(a.show)]; g = g[(g.m >= 568) & (g.m <= 615)]
        z2 = pd.DataFrame({k: z[k] for k in ("o", "c")}, index=t); z2 = z2[~z2.index.duplicated(keep="last")]
        print(f"{a.show} 1-minute bars (New York):")
        for ts, r in g.iterrows(): print(f"  {ts:%H:%M}  O {z2.o[ts]:9.2f}  H {r.h:9.2f}  L {r.l:9.2f}  C {z2.c[ts]:9.2f}")
        return
    checks = [("low", x) for x in map(parse, a.low)] + [("high", x) for x in map(parse, a.high)] + [("at", x) for x in map(parse, a.at)]
    if not checks: sys.exit("give at least one --low / --high / --at")
    lo_all = min(x[1] for _, x in checks); hi_all = max(x[2] for _, x in checks)
    pmin = min(x[0] for _, x in checks) - 50; pmax = max(x[0] for _, x in checks) + 50
    cand = df[(df.m >= lo_all) & (df.m <= hi_all) & (df.l <= pmax) & (df.h >= pmin)].d.unique()
    out = []
    for d in cand:
        g = df[df.d == d]; err = 0.0; ok = True
        for kind, (p, m0, m1) in checks:
            w = g[(g.m >= m0) & (g.m <= m1)]
            if not len(w): ok = False; break
            if kind == "low": e = abs(w.l.min() - p)
            elif kind == "high": e = abs(w.h.max() - p)
            else: e = 0.0 if (w.l.min() <= p <= w.h.max()) else min(abs(w.l.min() - p), abs(w.h.max() - p))
            err += e; ok &= e <= a.tol
        out.append((err, d.date(), ok))
    out.sort()
    print(f"{len(cand)} days with prices in range; best matches (total error in points):")
    for err, d, ok in out[:a.top]: print(f"  {d} ({pd.Timestamp(d).day_name()[:3]})  error {err:6.2f}  {'<- all within tolerance' if ok else ''}")


if __name__ == "__main__":
    main()
