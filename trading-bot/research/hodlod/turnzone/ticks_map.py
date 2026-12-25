"""The map: where good bottom / top ticks are. Good = 4 times the risk before the stop. By hour, by how long the low is the lowest, by level taken (price went under it by at most .12 sigma, then came back) or touched, by risk size. Seen from the trade's side, highs mirrored.
gross R per trade (before costs) with a 4R target, 2012-19 | 2020-23 | 2023-26, NQ and ES.   python ticks_map.py -> ticks_map.txt"""
from zones import *; from ticks_build import LV, TG
tt = lambda x: x.mean() / x.std() * len(x) ** .5 if len(x) > 5 and x.std() > 0 else -9
E = pd.concat([pd.read_pickle(f"{TMP}/ticks_{m}.pkl") for m in ("NQ", "ES")], ignore_index=True); E["per"] = np.where(E.day < C0, 0, np.where(E.day < C1, 1, 2)); HB = (0, 120, 360, 480, 660, 810, 930, 960, 1020, 1080, 1200, 1290); HN = ("18-20", "20-00", "00-02", "02-05", "05-07:30", "07:30-09:30", "09:30-10", "10-11", "11-12", "12-14", "14-15:30"); E["hb"] = np.digitize(E.e, HB) - 1
def row(lab, q): print(f"  {lab:30}" + " || ".join(f"{m} " + " | ".join(f"{len(z):6d} {(z.r4 >= 4).mean():.0%} {z.r4.mean():+.2f} ({tt(z.r4):+.1f})" for j in (0, 1, 2) for z in [q[(q.m == m) & (q.per == j)]] if len(z)) for m in ("NQ", "ES")))
if __name__ == "__main__":
    print("n, share that made 4R, gross R (t)"); row("all", E); print("\nhour"); [row(n, E[E.hb == k]) for k, n in enumerate(HN)]
    print("\nlowest of how many minutes back"); [row(f"{a}-{b}", E[(E.look >= a) & (E.look < b)]) for a, b in ((15, 30), (30, 60), (60, 120), (120, 300), (300, 900), (900, 3000))]
    print("\nrisk, NQ points"); [row(f"{a}-{b}", E[(E.R * np.where(E.m == "ES", 4, 1) >= a) & (E.R * np.where(E.m == "ES", 4, 1) < b)]) for a, b in ((0, 8), (8, 15), (15, 25), (25, 41))]
    print("\nlevel swept: low under it by 0-.12 sigma, entry back above"); [row(l, E[(E["L " + l] <= 0) & (E["L " + l] > -.12) & (E["L " + l] + E.risk > 0)]) for l in LV]
    print("\nlevel held: low 0-.04 sigma above it"); [row(l, E[(E["L " + l] > 0) & (E["L " + l] <= .04)]) for l in LV]
    print("\nshare of the days' final lows / highs by hour, NQ"); W = world("NQ")
    for a, b in ((C0, C1), (C1, pd.Timestamp("2027-01-01"))):
        k = (W["day"] >= a) & (W["day"] < b); lo = W["X"]["l"][k][:, :END].argmin(1); hi = W["X"]["h"][k][:, :END].argmax(1); print(f"  {a.year}-{b.year}: " + ", ".join(f"{n} {np.mean((lo >= x) & (lo < y)):.0%}/{np.mean((hi >= x) & (hi < y)):.0%}" for n, x, y in zip(HN + ("15:30-16:45",), HB, HB[1:] + (END,))))
