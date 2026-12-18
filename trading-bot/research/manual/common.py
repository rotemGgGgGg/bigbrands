"""Shared rules for the manual-playbook replay (PLAYBOOK_V1.md is locked; this file only implements it).
Data: Databento NQ 1-minute via hodlod.load (sessions 18:00 -> 17:00 New York, full days only). Session minute 0 = 18:00.
  signal (playbook 1): yesterday's RTH candle = 16:00 close vs 09:30 open; today = 09:45 price vs 09:00 open (the open of
    the 09:45 minute vs the open of the 09:00 minute, as convex.py); they must DISAGREE; direction = today's; FOMC skipped.
  ATR: mean of the previous 14 full-session ranges (18:00-17:00), known at the open (convex.py's definition).
  trade resolution (playbook 3, baseline 5): stop first when stop and target share a minute; target 10R; flat at 15:55
    (the close of the 15:54 minute); cost 1 NQ point a round trip, in R = 1 / stop in points.
  baseline (playbook 5): entry at the 09:45 open; stop 0.15 ATR, 10R or 15:55; and the 0.25 ATR runner (break-even at
    +2R, then trail 2R behind the best price; convex.py's rule)."""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "hodlod"))
import hodlod as S1

M0900, M0930, M0945, M1200, M1555, M1600 = 900, 930, 945, 1080, 1315, 1320
COST = 1.0
TICK = 0.25
# FOMC statement days. 2014-2019 from the Fed's calendars; 2020-2026 = research/quant_loop/iter03_fomc.py + Oct/Dec 2026.
FOMC = set(pd.to_datetime("""
2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29 2014-12-17
2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16
2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14
2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2026-10-28 2026-12-09""".split()))
try:
    import re
    _t = open(os.path.join(H, "..", "quant_loop", "iter03_fomc.py"), encoding="utf-8").read()
    FOMC |= set(pd.to_datetime(re.search(r'F = """(.*?)"""', _t, re.S).group(1).split()))
except Exception:
    pass


def load():
    D = S1.load("NQ")
    rng = D["H"].max(1) - D["L"].min(1)
    atr = np.full(len(rng), np.nan)
    for s in range(14, len(rng)): atr[s] = rng[s - 14:s].mean()
    D["atr14"] = atr
    return D


def signal(D, s, fomc_skip=True):
    """+1 / -1 = trade direction, 0 = no trade"""
    if s < 15 or not D["valid"][s] or not np.isfinite(D["atr14"][s]): return 0
    if fomc_skip and D["d"][s] in FOMC: return 0
    yd = np.sign(D["C"][s - 1, M1600 - 1] - D["O"][s - 1, M0930])
    td = np.sign(D["O"][s, M0945] - D["O"][s, M0900])
    return int(td) if (yd and td and yd != td) else 0


def resolve(D, s, side, entry, stop, first, T=10.0, runner=False):
    """net R. Management from minute `first` to 15:54; flat at the close of 15:54."""
    Hs, Ls, Cs = D["H"][s], D["L"][s], D["C"][s]
    R = abs(entry - stop)
    if R <= 0: return np.nan
    st, best = stop, entry
    for i in range(first, M1555):
        if (side == 1 and Ls[i] <= st) or (side == -1 and Hs[i] >= st): return (side * (st - entry) - COST) / R
        if not runner:
            tg = entry + side * T * R
            if (side == 1 and Hs[i] >= tg) or (side == -1 and Ls[i] <= tg): return (T * R - COST) / R
        else:
            best = max(best, Hs[i]) if side == 1 else min(best, Ls[i])
            if side * (best - entry) >= 2 * R:
                st = max(st, best - 2 * R, entry) if side == 1 else min(st, best + 2 * R, entry)
    return (side * (Cs[M1555 - 1] - entry) - COST) / R


def baseline(D, s, side, k=0.15, runner=False):
    e = D["O"][s, M0945]; st = e - side * k * D["atr14"][s]
    return resolve(D, s, side, e, st, M0945, 10.0, runner)


def hhmm(m):
    return f"{(m + 1080) // 60 % 24:02d}:{(m + 1080) % 60:02d}"


def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0
