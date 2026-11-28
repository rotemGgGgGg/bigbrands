"""OTE as a real account would trade it: ONE position at a time.

Rules (fixed before this run, from ote_check.py where NY AM was the best window on 2020-23 and held on 2024-26):
  legs   : zigzag on 1-minute NQ from 00:00 NY, reversal 0.25% of price (as in ote_zones.py)
  entry  : limit at 0.705 of a valid leg, filled only if price trades 2 ticks through; only while flat
  stop   : leg origin A (-2 ticks) ; target: B (leg extreme) or B + 0.27 x leg
  window : entries 09:30-12:00 NY (also shown: 09:30-15:45); every position closed at 15:45; cost 1 pt per trade
Choose on 2020-23, judge on 2024-26.

    python dfr/ote_live.py                              (NQ, strict: the fill minute is checked for the stop)
    python dfr/ote_live.py --loose                      (the earlier, looser version, for comparison)
    set EDGE_SYMBOL=ES  then  python dfr/ote_live.py    (same rules, untouched market - Windows cmd)
"""
import numpy as np
from dfr_zones import load
import ote_zones as OZ

from dfr_zones import SYMBOL
# per market: tick size and a conservative round-trip cost (commission + about 2 ticks of slippage), in index points
TICK, COST = {"NQ": (0.25, 1.0), "ES": (0.25, 0.75), "YM": (1.0, 3.0), "RTY": (0.1, 0.4)}[SYMBOL]
import sys as _sys
STRICT = "--loose" not in _sys.argv          # default: a fill minute that also touches the stop counts as a loss
WINS = (("NY AM 09:30-12:00", 930, 1080), ("NY 09:30-15:45", 930, 1305))


def day_trades(s, w0, w1, tgt):
    h, l, c = s["h"], s["l"], s["c"]; th = OZ.TH * s["C"]; out = []
    state, piv = 0, None; hi, lo = h[OZ.T0], l[OZ.T0]; legs = {1: None, -1: None}
    pos = None                                                   # (d, e, st, tp, R, j_in)
    for j in range(OZ.T0, OZ.T1):
        if pos is not None:                                      # manage the open position (stop first)
            d, e, st, tp, R, j_in = pos
            if (d == 1 and l[j] <= st) or (d == -1 and h[j] >= st): out.append((j_in, -1.0 - COST / R)); pos = None
            elif (d == 1 and h[j] >= tp) or (d == -1 and l[j] <= tp): out.append((j_in, (tp - e) * d / R - COST / R)); pos = None
        for d in (1, -1):                                        # leg bookkeeping + entry signals
            g = legs[d]
            if g is None or g[2]: continue
            A, B = g[0], g[1]; size = abs(B - A)
            if size < th: continue
            if (d == 1 and l[j] < A) or (d == -1 and h[j] > A): g[2] = True; continue
            e = B - d * 0.705 * size
            if (d == 1 and l[j] <= e - 2 * TICK) or (d == -1 and h[j] >= e + 2 * TICK):
                g[2] = True
                if pos is None and w0 <= j < w1:
                    st = A - d * 2 * TICK; tp = B if tgt == "B" else B + d * 0.27 * size
                    if STRICT and ((d == 1 and l[j] <= st) or (d == -1 and h[j] >= st)):
                        out.append((j, -1.0 - COST / abs(e - st)))         # the fill minute already ran through the stop
                    else:
                        pos = (d, e, st, tp, abs(e - st), j)
        if state == 1:
            if h[j] > hi: hi = h[j]; legs[1] = [piv, hi, False]
            if l[j] <= hi - th: state, piv, lo = -1, hi, l[j]; legs[-1] = [hi, lo, False]
        elif state == -1:
            if l[j] < lo: lo = l[j]; legs[-1] = [piv, lo, False]
            if h[j] >= lo + th: state, piv, hi = 1, lo, h[j]; legs[1] = [lo, hi, False]
        else:
            hi, lo = max(hi, h[j]), min(lo, l[j])
            if h[j] >= lo + th: state, piv, hi = 1, lo, h[j]; legs[1] = [lo, hi, False]
            elif l[j] <= hi - th: state, piv, lo = -1, hi, l[j]; legs[-1] = [hi, lo, False]
        for d in (1, -1):
            g = legs[d]
            if g is not None and state != d and ((d == 1 and h[j] > g[1]) or (d == -1 and l[j] < g[1])): g[2] = True
    if pos is not None:
        d, e, st, tp, R, j_in = pos; out.append((j_in, (c[OZ.T1 - 1] - e) * d / R - COST / R))
    return out


def report(rows, lo, hi):
    x = [(d, r) for d, r in rows if lo <= d.year <= hi]
    r = np.array([v for _, v in x]); daily = {}
    for d, v in x: daily[d] = daily.get(d, 0.0) + v
    dv = np.array(list(daily.values()))
    eq = np.cumsum(r); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min() if len(r) else np.nan
    streak = cur = 0
    for v in r: cur = cur + 1 if v < 0 else 0; streak = max(streak, cur)
    t = dv.mean() / dv.std(ddof=1) * np.sqrt(len(dv)) if len(dv) > 2 else np.nan
    return f"{len(r):5d} {len(r) / max(len(dv), 1):4.1f} {100 * (r > 0).mean():5.1f} {r.mean():+.3f} {t:5.2f} {dd:7.1f} {streak:4d}"


if __name__ == "__main__":
    S = [s for s in load() if s["d"].year >= 2020]
    print(f"{SYMBOL}: {len(S)} sessions {S[0]['d'].date()} .. {S[-1]['d'].date()}, cost {COST} pt per trade, "
          f"{'STRICT (fill minute checked for the stop)' if STRICT else 'LOOSE (as before)'}\n", flush=True)
    print(" window             target | 2020-23 (choose): n  /day  win%   avgR  t(d)  maxDD  lose |"
          " 2024-26 (judge): n  /day  win%   avgR  t(d)  maxDD  lose")
    for name, w0, w1 in WINS:
        for tgt in ("B", "ext"):
            rows = [(s["d"], r) for s in S for _, r in day_trades(s, w0, w1, tgt)]
            print(f" {name:18} {tgt:6} |       {report(rows, 2020, 2023)} |      {report(rows, 2024, 2026)}", flush=True)
            if name.startswith("NY AM") and tgt == "ext":
                print("   by year, total R: " + "  ".join(f"{y}:{sum(r for d, r in rows if d.year == y):+.0f}" for y in range(2020, 2027)))
    print("\nt(d) = t on daily sums. maxDD and 'lose' (longest losing streak) in trades/R. Pass = positive in both periods.")
