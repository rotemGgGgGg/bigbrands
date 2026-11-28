"""OTE as a real account would trade it: ONE position at a time.

Rules (fixed before this run, from ote_check.py where NY AM was the best window on 2020-23 and held on 2024-26):
  legs   : zigzag on 1-minute NQ from 00:00 NY, reversal 0.25% of price (as in ote_zones.py)
  entry  : limit at 0.705 of a valid leg, filled only if price trades 2 ticks through; only while flat
  stop   : leg origin A (-2 ticks) ; target: B (leg extreme) or B + 0.27 x leg
  window : entries 09:30-12:00 NY (also shown: 09:30-15:45); every position closed at 15:45; cost 1 pt per trade
Choose on 2020-23, judge on 2024-26.

    python dfr/ote_live.py                              (NQ)
    set EDGE_SYMBOL=ES  then  python dfr/ote_live.py    (same rules, untouched market - Windows cmd)
"""
import numpy as np
from dfr_zones import load
import ote_zones as OZ
import ote_core as K

from dfr_zones import SYMBOL
# per market: tick size and a conservative round-trip cost (commission + about 2 ticks of slippage), in index points
TICK, COST = {"NQ": (0.25, 1.0), "ES": (0.25, 0.75), "YM": (1.0, 3.0), "RTY": (0.1, 0.4)}[SYMBOL]
WINS = (("NY AM 09:30-12:00", 930, 1080), ("NY 09:30-15:45", 930, 1305))


def day_trades(s, w0, w1, tgt):
    """one position at a time; fills, stops and exits from ote_core. Returns [(entry minute, R after cost)]."""
    rows = []
    for ev in K.scan(s, 0.705, 2, w0, w1, OZ.T1, TICK):
        d = ev["d"]; st = ev["A"] - d * 2 * TICK; tp = ev["B"] if tgt == "B" else ev["B"] + d * 0.27 * ev["size"]
        pts, xm = K.exit_trade(s, ev["j"], d, ev["e"], st, tp, OZ.T1); R = abs(ev["e"] - st)
        rows.append(dict(j=ev["j"], xm=xm, r=pts / R - COST / R))
    return [(x["j"], x["r"]) for x in K.one_at_a_time(rows)]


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
          f"fills/stops/exits from ote_core (tested by test_ote_core.py)\n", flush=True)
    print(" window             target | 2020-23 (choose): n  /day  win%   avgR  t(d)  maxDD  lose |"
          " 2024-26 (judge): n  /day  win%   avgR  t(d)  maxDD  lose")
    for name, w0, w1 in WINS:
        for tgt in ("B", "ext"):
            rows = [(s["d"], r) for s in S for _, r in day_trades(s, w0, w1, tgt)]
            print(f" {name:18} {tgt:6} |       {report(rows, 2020, 2023)} |      {report(rows, 2024, 2026)}", flush=True)
            if name.startswith("NY AM") and tgt == "ext":
                print("   by year, total R: " + "  ".join(f"{y}:{sum(r for d, r in rows if d.year == y):+.0f}" for y in range(2020, 2027)))
    print("\nt(d) = t on daily sums. maxDD and 'lose' (longest losing streak) in trades/R. Pass = positive in both periods.")
