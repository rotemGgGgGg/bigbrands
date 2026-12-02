"""Dump NQ 1-minute bars of the BOT NQ ground-truth days (Nov 2026) for 08:00-12:30 New York into botnq/nov_1m.csv,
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
    for j in range(840, 1111):                                   # minute index from 18:00 NY: 840 = 08:00, 1110 = 12:30
        ny = (18 * 60 + j) % 1440; il = (ny + 7 * 60) % 1440
        out.append(f"{d.date()},{ny // 60:02d}:{ny % 60:02d},{il // 60:02d}:{il % 60:02d},"
                   f"{s['o'][j]:.2f},{s['h'][j]:.2f},{s['l'][j]:.2f},{s['c'][j]:.2f},{int(s['v'][j])}")
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nov_1m.csv")
open(f, "w").write("\n".join(out) + "\n")
print(f"{len(out) - 1} bars, {len(out) // 271} days -> {f}")
