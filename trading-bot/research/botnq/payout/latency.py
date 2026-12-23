"""His +4 / 60 shape on the tick year with a delayed fill: the stop order is touched at one tick and filled at the last trade
D milliseconds later; target and stop hang on the real fill. Writes one trade file per delay for latency.mjs."""
import os, sys, glob, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); T = os.environ["BT_TMP"]
from gap_dates import NFP, CPI, FOMC
DELAYS = (0, 10, 20, 50, 100, 250, 500, 1000); WIN = {1: (0, 360, 600), 2: (540, 605, 780)}
M = json.load(open(os.path.join(T, "pay_ticks.json"))); days = M["days"]; R = []; steps = []
FILES = sorted(glob.glob(os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks", "MNQ *.Last.npz")))


def news(d):
    if d in NFP or d in CPI: return 510
    return 840 if d in FOMC else None


for fn in FILES:
    z = np.load(fn); t, p = z["t"], z["p"].astype(np.float32); g0 = np.diff(t[:200000]); steps.append(int(np.gcd.reduce(g0[g0 > 0])))
    def at(d, m): return int(np.searchsorted(t, (d + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value))
    for i, ds in enumerate(days):
        d = pd.Timestamp(ds); e = at(d, 960); vol = e - at(d, 0); base = d.tz_localize("America/New_York").tz_convert("UTC").value; ev = news(d)
        if vol < 20000: continue
        for bot, (a, b, u) in WIN.items():
            j0, j, k = at(d, a), at(d, b), at(d, u)
            if j - j0 < 100 or k - j < 100: continue
            hi, lo = float(p[j0:j].max()), float(p[j0:j].min()); w = p[j:k]
            for s, lv, hit in ((1, hi, w >= hi), (-1, lo, w <= lo)):
                if not hit.any(): continue
                n0 = j + int(hit.argmax())
                for dl in DELAYS:
                    n = min(int(np.searchsorted(t, t[n0] + dl * 10**6, "right")) - 1, e - 1) if dl else n0
                    f = n + 1 if dl else n
                    q = float(p[n]); x = (p[f:e] - q) * s; tt = t[f:e]
                    if not len(x): continue
                    A, B = x >= 4.25, x <= -60; ia = int(A.argmax()) if A.any() else 10**9; ib = int(B.argmax()) if B.any() else 10**9
                    g = min(ia, ib, len(x) - 1); win = ia < ib; v = 4.0 if win else float(x[g]); m0, m1 = (t[n] - base) / 6e10, (tt[g] - base) / 6e10
                    bl = ev is not None and m0 <= ev + 2 and m1 >= ev - 2
                    R.append((dl, ds, vol, i, m0, m1, v, 4.0 if win else min(max(float(x[:g + 1].max()), 0), 4), max(float(-x[:g + 1].min()), 0), int(bl), int(win), bot, (q - lv) * s, (tt[g] - t[n]) / 1e9))
D = pd.DataFrame(R, columns="dl date vol di m0 m1 p mf ma bl win bot slip sec".split()); D = D[D.vol == D.groupby("date").vol.transform("max")]
print("smallest timestamp step in ns, per file:", steps)
for dl, g in D.groupby("dl"):
    g = g.sort_values(["di", "m0"]); g[["di", "m0", "m1", "p", "mf", "ma", "bl", "win", "bot"]].astype(np.float32).values.tofile(os.path.join(T, f"pay_lat{dl}.bin"))
    json.dump(dict(days=days, sets=[dict(kind="bot", seed=0, tp=4, sl=60, tx=0, a=0, b=len(g))]), open(os.path.join(T, f"pay_lat{dl}.json"), "w"))
    net = g.p - .67
    print(f"{dl:5d} ms | trades {len(g)} | fill worse than the level: mean {g.slip.mean():.2f}, median {g.slip.median():.2f}, 90 % {g.slip.quantile(.9):.2f} pts | win {g.win.mean():.1%} | after commission {net.mean():+.2f} pts = ${2 * net.mean():+.2f} | t {net.mean() / net.std() * len(g) ** .5:.1f} | winners' median time {g.sec[g.win == 1].median():.1f} s")
