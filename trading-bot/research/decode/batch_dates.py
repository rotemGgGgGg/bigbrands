"""Date every screenshot in a clue file at once (one data load). Each line: id | from | to | note | finddate checks | tol.
    python decode\\batch_dates.py decode\\rg_screens.txt
Prints, per screenshot, the best 3 dates inside its window with the total error in points."""
import os, sys, shlex, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from finddate import DATA, parse


def main(path):
    z = dict(np.load(os.path.join(DATA, "NQ.npz")))
    fw = os.path.join(DATA, "NQ_forward.npz")
    if os.path.exists(fw):
        f = dict(np.load(fw)); z = {k: np.r_[z[k], f[k]] for k in ("t", "o", "h", "l", "c")}
    t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    df = pd.DataFrame({"h": z["h"], "l": z["l"]}, index=t); df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df[df.index >= "2025-10-01"]; df["d"] = df.index.normalize(); df["m"] = df.index.hour * 60 + df.index.minute
    for line in open(path, encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        sid, a, b, note, args, tol = [x.strip() for x in line.split("|")]
        tok = shlex.split(args); checks = []
        for k in range(0, len(tok), 2): checks.append((tok[k][2:], parse(tok[k + 1])))
        out = []
        for d in pd.date_range(a, b):
            g = df[df.d == d]
            if not len(g): continue
            err, ok = 0.0, True
            if any(not ((g.m >= m0) & (g.m <= m1)).any() for _, (p, m0, m1) in checks): continue   # no bars in a window: not this day
            for kind, (p, m0, m1) in checks:
                w = g[(g.m >= m0) & (g.m <= m1)]
                e = abs(w.l.min() - p) if kind == "low" else abs(w.h.max() - p) if kind == "high" else \
                    (0.0 if w.l.min() <= p <= w.h.max() else min(abs(w.l.min() - p), abs(w.h.max() - p)))
                err += e; ok &= e <= float(tol)
            out.append((err, d.date(), ok))
        out.sort()
        best = "  ".join(f"{d} ({pd.Timestamp(d).day_name()[:3]}) {e:.1f}{' OK' if ok else ''}" for e, d, ok in out[:3]) or "no data in window"
        print(f"{sid}  {note[:55]:55s} -> {best}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "rg_screens.txt"))
