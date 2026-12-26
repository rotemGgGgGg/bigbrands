"""Find the five screenshot trades (26 Dec 2026) in the minute data, whatever clock the chart used: entry price at a turn, price later, nothing beyond the stop in between."""
from zones import *
W = world("NQ"); X = W["X"]; day = W["day"]; H, L, C = (X[k].reshape(-1) for k in "hlc"); T = np.repeat(day.values, M1) + (np.tile(np.arange(M1), len(day)) * 60 - 6 * 3600).astype("timedelta64[s]"); print("data to", day[-1], len(day))
#      name side entry  extreme-tol  price-then minutes-between (from the picture) stop
CASES = [("1 long 13 Apr", 1, 24924.75, 24992.5, 20, 55, 4), ("2 long", 1, 28014.75, 28225.5, 60, 110, 12.75), ("3 short", -1, 28045.25, 27625.5, 600, 800, 25), ("4 short", -1, 29343., 29161.5, 40, 70, 12.25), ("5 short", -1, 29189.75, 29077.25, 40, 65, 12)]
for nm, g, p, q, a, b, s in CASES:
    lo, hi = (L, H) if g == 1 else (-H, -L); P, Q = p * g, q * g; i = np.flatnonzero((lo <= P + .01) & (lo > P - s) & (hi >= P)); res = []
    for j in i:
        w = slice(j, j + b); 
        if len(lo[w]) < b or lo[w].min() <= P - s: continue
        k = np.flatnonzero((lo[j + a:j + b] <= Q) & (hi[j + a:j + b] >= Q))
        if len(k): pre = lo[max(j - 60, 0):j + 1].min(); res.append((round(float(P - lo[w].min()), 2), str(T[j])[:16], round(float(hi[w].max() * g), 2), int(a + k[-1]), round(float(pre - P), 2)))
    res.sort(key=lambda r: r[1]); out = []
    for r in res:
        if not out or r[1][:13] != out[-1][1][:13]: out.append(r)
    print(nm, len(out)); [print("   beyond entry", r[0], "| NY", r[1], "| best", r[2], "| minutes to price", r[3], "| 60m low vs entry", r[4]) for r in out[-14:]]
