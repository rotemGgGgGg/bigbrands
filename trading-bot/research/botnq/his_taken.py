"""Does his live bot skip any of our signals? Every signal of the two entries on the days whose chart we have, against the trades he showed.   python his_taken.py"""
import os, glob, numpy as np, pandas as pd
F = np.load(glob.glob(os.path.expanduser("~/edge-data/ticks/MNQ 12-26*.npz"))[0]); t, p = F["t"], F["p"]; ns = lambda d, m: (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").value
H = pd.read_csv("trades_exact.csv"); tot = took = 0
for d, ch in H.groupby("date"):
    for b, (x, y, u) in enumerate(((0, 360, 600), (540, 605, 780)), 1):
        i, j, k = (int(np.searchsorted(t, ns(d, q))) for q in (x, y, u))
        if j - i < 1000: print(d, "no ticks"); continue
        for s, lv in ((1, p[i:j].max()), (-1, p[i:j].min())):
            w = (p[j:k] - lv) * s >= 0
            if not w.any(): continue
            m = (t[j + int(w.argmax())] - ns(d, 0)) / 6e10; hit = [r for r in ch.itertuples() if (r.side == "long") == (s > 0) and 0 <= m - (int(r.t0[:2]) * 60 + int(r.t0[3:]) - 420) < r.tf]; tot += 1; took += bool(hit); print(d, "BOT", b, "long" if s > 0 else "short", f"{int(m//60):02d}:{int(m%60):02d}", "TAKEN" if hit else "not on his chart")
print("signals", tot, "taken", took, "| charted days", H.date.nunique())
