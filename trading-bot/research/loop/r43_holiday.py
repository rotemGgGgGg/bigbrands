"""Round 43 - fade the pre-holiday session's RTH move from the next session's open to 12:00 (NQ, sister ES).
    python loop\r43_holiday.py [--check]   -> loop\r43_holiday_results.txt
"""
import os, sys, numpy as np, pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, Holiday, nearest_workday, USMartinLutherKingJr, USPresidentsDay,
                                    GoodFriday, USMemorialDay, USLaborDay, USThanksgivingDay)
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import battery as B
import r21_s1_poc_ifvg as S1
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
R0, CL, X12 = 930, 1319, 1079


class NYSE(AbstractHolidayCalendar):
    rules = [Holiday("NewYear", month=1, day=1, observance=nearest_workday), USMartinLutherKingJr, USPresidentsDay, GoodFriday,
             USMemorialDay, Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
             Holiday("July4", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
             Holiday("Christmas", month=12, day=25, observance=nearest_workday)]


HOL = set(d.date() for d in NYSE().holidays("2010-01-01", "2027-12-31"))


def trades(sym, cost_mult=1.0, late=0, control=False):
    S = [s for s in S1.load(sym) if s["d"].date() not in HOL]; cost = S1.COSTS[sym] * cost_mult; out = []
    for i in range(1, len(S)):
        p, s = S[i - 1], S[i]
        if s["d"].year < 2012 or (s["d"] - p["d"]).days > 5: continue
        gap_hol = any((p["d"] + pd.Timedelta(days=k)).date() in HOL for k in range(1, (s["d"] - p["d"]).days))
        if gap_hol == control: continue
        side = -int(np.sign(float(p["c"][CL]) - float(p["o"][R0])))
        if side == 0: continue
        e = float(s["o"][R0 + late]); x = float(s["c"][X12])
        out.append((s["d"], side * (x - e) / e, cost / e))
    return out


if __name__ == "__main__":
    S = S1.load("NQ"); E = S1.load("ES")
    say(f"NQ {S[0]['d'].date()} .. {S[-1]['d'].date()} ({len(S)}) | ES {E[0]['d'].date()} .. {E[-1]['d'].date()} ({len(E)})")
    if "--check" in sys.argv:
        say("holidays 2024: " + ", ".join(str(d) for d in sorted(HOL) if d.year == 2024))
        say("trades 2024 (session after the holiday): " + ", ".join(str(r[0].date()) for r in trades("NQ") if r[0].year == 2024)); sys.exit()
    net = np.array([g - c for d, g, c in trades("NQ") if d.year <= 2019])
    say(f"\n## 2012-19 (one variant): n {len(net)} | avg {1e4 * net.mean():+.1f} bp | t {B._t(net):+.2f} | win {100 * np.mean(net > 0):.0f}%\n")
    def make(data="main", cost_mult=1.0, late=0, control=False):
        return trades("NQ" if data == "main" else "ES", cost_mult, late, control)
    v = B.run("pre-holiday fade NQ (sister ES)", make, sister=True, say=say)
    say(f"\nVERDICT round 43: {v}")
    open(os.path.join(H, "r43_holiday_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
