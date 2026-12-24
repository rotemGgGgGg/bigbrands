# Wide search: range-edge touch with realistic fills (24 Dec 2026)
Result: nothing passes every rule. Report for Rotem: REPORT.md.

Order: `base.py` (minute matrices, entries, exits, filters) -> `search.py` -> `pick.py` (picks.json, committed before the judgement) -> `flow1s.py`, `tickcache.py`, `tick_engine.py` -> `judge.py`, `placebo2.py` -> `flow.py pick`, `flow.py judge`, `flow_stability.py` -> `report.py`. Set BT_TMP. All steps take under a minute each.

- Selection 23 Oct 2023 - 15 Dec 2025: 26 months. (38 months is the whole history INCLUDING the tick year, so it cannot be used for choosing.) Judgement 16 Dec 2025 - 11 Dec 2026, 256 days.
- 240 entries x 560 exits x 375 filter pairs = 50.4M on bars; 26.3M order-flow combinations, chosen on the first 128 tick days, judged on the other 128.
- Fills: follow = market 50 ms after the touch; fade = limit, one tick beyond. Stops market 50 ms later. $1.34 commission. On bars a flat 1.25 points a follow entry.
- Checks: bars against ticks on identical trades, bars are 0.57 (follow) and 0.85 (fade) points a trade WORSE, so the selection was not inflated. A separate tick-by-tick recount of the 20 main judged picks differs by 0.0.
- Two controls of 500 versions. The requested one keeps the trade's day; that day is known to reach the edge, so it is too strong against breakouts and too weak against fades. The second draws random days.
- Main track: 4 of 20 positive, mean of the 20 is -3.7 points; none beats 95 % of either control.
- Order flow: 14 of 20 positive, pooled +2.7 points, 95 % range by day -0.9 to +6.5: not distinguishable from zero. Neighbours 52 % positive.
- The one that beat both controls (06:00-09:30 fade, second touch, 60/60: 99.8 % / 98.2 %): one of 20 at 98.2 % happens by luck about 30 % of the time; without the flow condition it made +14.1 in the same half year, so the flow is not the source;
  that parent (entry at the touch) lost 3.0 a trade on the 26 months (544 trades, bars). The flow condition itself cannot be tested there: no ticks.
- Limits: one tick year, one instrument; the pass rule also asked t >= 2, added by me before the judgement. The order-flow judgement half was already used to judge the main track, but the flow picks were frozen before their own judgement.
