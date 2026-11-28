"""'No FVG in the leg' = mostly legs that took 1-2 minutes (spikes). Spikes are where backtests lie most: fills and
stop slippage are worst there. This stress-tests the OTE edge by leg duration, cost, fill depth and news minutes.

Base OTE as ote_mega.py (entry 0.705, stop at the leg origin A - 2 ticks, target B + 0.27 x leg, NY 09:30-15:45),
evaluated per trade, t on daily sums, choose 2020-23 / judge 2024-26.
  1. by leg duration (minutes from A to B): 1-2, 3-5, 6-15, 16-30, 31+
  2. cost per trade 1 / 2 / 3 / 5 pt (slippage on spikes)
  3. fill only if price trades 2 / 4 / 8 ticks through the limit
  4. without the news / open minutes (08:30, 09:30, 10:00, 14:00 + 5 minutes)
Everything is printed for ALL legs and for the fast legs (<= 5 minutes) separately.

    python dfr/ote_spike_check.py      (~10 minutes)
"""
import itertools, numpy as np, pandas as pd
from dfr_zones import load
import ote_zones as OZ

TICK, W0, W1, EOD = 0.25, 930, 1305, 1305
NEWS = [(870, 875), (930, 935), (960, 965), (1200, 1205)]          # 08:30, 09:30, 10:00, 14:00 NY (+5 min) in session minutes


def events(s, thru):
    """OTE base trades with gross points kept, so cost can be applied afterwards."""
    h, l, c = s["h"], s["l"], s["c"]; th = OZ.TH * s["C"]; out = []
    state, piv, pivT = 0, None, None; hi, lo, hiT, loT = h[OZ.T0], l[OZ.T0], OZ.T0, OZ.T0; legs = {1: None, -1: None}
    for j in range(OZ.T0, EOD):
        for d in (1, -1):
            g = legs[d]
            if g is None or g[2]: continue
            A, B = g[0], g[1]; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A): g[2] = True; continue
            e = B - d * 0.705 * size
            if (d == 1 and l[j] <= e - thru * TICK) or (d == -1 and h[j] >= e + thru * TICK):
                g[2] = True
                if W0 <= j < W1:
                    st = A - d * 2 * TICK; tp = B + d * 0.27 * size; R = abs(e - st)
                    if (d == 1 and l[j] <= st) or (d == -1 and h[j] >= st): pts = -R
                    else:
                        sh, sl = h[j + 1:EOD], l[j + 1:EOD]
                        ks = np.flatnonzero(sl <= st if d == 1 else sh >= st); kt = np.flatnonzero(sh >= tp if d == 1 else sl <= tp)
                        ks = ks[0] if len(ks) else None; kt = kt[0] if len(kt) else None
                        if ks is not None and (kt is None or ks <= kt): pts = -R
                        elif kt is not None: pts = (tp - e) * d
                        else: pts = (c[EOD - 1] - e) * d
                    out.append(dict(j=j, d=d, R=R, pts=pts, dur=g[4] - g[3]))
        if state == 1:
            if h[j] > hi: hi, hiT = h[j], j; legs[1] = [piv, hi, False, pivT, hiT]
            if l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        elif state == -1:
            if l[j] < lo: lo, loT = l[j], j; legs[-1] = [piv, lo, False, pivT, loT]
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
        else:
            if h[j] > hi: hi, hiT = h[j], j
            if l[j] < lo: lo, loT = l[j], j
            if h[j] >= lo + th: state, piv, pivT, hi, hiT = 1, lo, loT, h[j], j; legs[1] = [lo, hi, False, loT, j]
            elif l[j] <= hi - th: state, piv, pivT, lo, loT = -1, hi, hiT, l[j], j; legs[-1] = [hi, lo, False, hiT, j]
        for d in (1, -1):
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    return out


def st(rows, cost):
    if len(rows) < 20: return len(rows), np.nan, np.nan, np.nan
    r = np.array([(x["pts"] - cost) / x["R"] for x in rows]); df = pd.Series(r).groupby(np.array([x["day"] for x in rows])).sum()
    return len(rows), float(r.mean()), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df))), float(np.median([x["R"] for x in rows]))


def line(name, rows, cost=1.0):
    a = st([x for x in rows if x["day"].year <= 2023], cost); b = st([x for x in rows if x["day"].year >= 2024], cost)
    print(f"  {name:34} | {a[0]:6d} {a[1]:+.3f} {a[2]:5.2f}  risk {a[3]:5.1f}pt | {b[0]:6d} {b[1]:+.3f} {b[2]:5.2f}  risk {b[3]:5.1f}pt", flush=True)


if __name__ == "__main__":
    S = load(); idx = [k for k, s in enumerate(S) if s["d"].year >= 2020 and k >= 20]
    EV = {}
    for thru in (2, 4, 8):
        EV[thru] = [dict(x, day=S[k]["d"]) for k in idx for x in events(S[k], thru)]
    E = EV[2]; fast = lambda x: x["dur"] <= 5
    hdr = "                                     | 2020-23:  n    avgR  t(d)  median risk | 2024-26:  n    avgR  t(d)  median risk"
    print("1. BY LEG DURATION (cost 1 pt, fill 2 ticks through)\n" + hdr)
    for lo_, hi_ in ((0, 2), (3, 5), (6, 15), (16, 30), (31, 9999)):
        line(f"leg {lo_}-{hi_ if hi_ < 9999 else '...'} min", [x for x in E if lo_ <= x["dur"] <= hi_])
    print("\n2. COST PER TRADE (fill 2 ticks through)\n" + hdr)
    for cost in (1.0, 2.0, 3.0, 5.0):
        line(f"all legs, cost {cost:.0f} pt", E, cost); line(f"legs <= 5 min, cost {cost:.0f} pt", [x for x in E if fast(x)], cost)
    print("\n3. FILL DEPTH (cost 1 pt)\n" + hdr)
    for thru in (2, 4, 8):
        line(f"all legs, {thru} ticks through", EV[thru]); line(f"legs <= 5 min, {thru} ticks through", [x for x in EV[thru] if fast(x)])
    print("\n4. WITHOUT NEWS / OPEN MINUTES (08:30, 09:30, 10:00, 14:00 + 5 min), cost 1 pt\n" + hdr)
    quiet = lambda x: not any(a <= x["j"] < b for a, b in NEWS)
    line("all legs, no news minutes", [x for x in E if quiet(x)]); line("legs <= 5 min, no news minutes", [x for x in E if fast(x) and quiet(x)])
    line("legs > 5 min, no news minutes", [x for x in E if not fast(x) and quiet(x)])
    print("\n5. HARSHEST: fill 4 ticks through, cost 3 pt, no news minutes\n" + hdr)
    H = [x for x in EV[4] if quiet(x)]
    line("all legs", H, 3.0); line("legs <= 5 min", [x for x in H if fast(x)], 3.0); line("legs > 5 min", [x for x in H if not fast(x)], 3.0)
