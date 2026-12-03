"""Dump NQ 1-minute bars of the BOT NQ ground-truth days (Nov 2026) for the whole 18:00-17:00 New York session into botnq/nov_1m.csv,
so the cloud side can match the author's arrows minute by minute. Columns: date, ny, il (Israel time = NY + 7 in Nov),
o, h, l, c, v. Raw NQ.v.0 prices (the same contract TradingView's NQ1! shows in Nov).

    python botnq\\dump_nov.py        then:  git add botnq\\nov_1m.csv  &  git commit -m "nov bars"  &  git push
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dfr"))
from dfr_zones import load

S = load(); out = ["date,ny,il,o,h,l,c,v"]
for s in S:
    d = s["d"]
    if not (d.year == 2026 and d.month in (10, 11, 12) and (d.month > 10 or d.day >= 19)): continue
    for j in range(0, 1380):                                     # the whole session 18:00 -> 17:00 NY (for 1H / 4H gaps)
        ny = (18 * 60 + j) % 1440; il = (ny + 7 * 60) % 1440
        out.append(f"{d.date()},{ny // 60:02d}:{ny % 60:02d},{il // 60:02d}:{il % 60:02d},"
                   f"{s['o'][j]:.2f},{s['h'][j]:.2f},{s['l'][j]:.2f},{s['c'][j]:.2f},{int(s['v'][j])}")
from dfr_zones import SYMBOL
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nov_full_1m.csv" if SYMBOL == "NQ" else f"nov_full_1m_{SYMBOL}.csv")
open(f, "w").write("\n".join(out) + "\n")
print(f"{len(out) - 1} bars, {len(out) // 1380} days -> {f}")
