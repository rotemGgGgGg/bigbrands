# Longest winning streak on the range-edge touch, and the OpenMarket indicator

Question: which version of "touch of the range high = long, touch of the low = short" gives the longest winning streak over about 3 years
(23 Oct 2023 - 11 Dec 2026), once with a small target and once with a target of 6-10 points. Large stops and adding contracts allowed.

**How:** 1.8M combinations on 26 months of 1-minute bars (`streak_search.py`), 60 picks frozen in `picks.json` (commit 06af871), then judged on a year of
real ticks (`judge.py`). The two versions below were chosen from the frozen list AFTER seeing the tick year, so that year is no longer a clean test of them.

| | A: target 4 | B: target 10 |
|---|---|---|
| Range / entries | 09:00-10:05 New York, first touch until 13:00 | same |
| Filter | no Thursday, only with the 1H structure | no Wednesday, only on the side of the day's direction (edge vs 18:00 open) |
| Stop / adds | 200 points, 1 add 20 points against | 300 points, 2 adds every 20 points against |
| Trades / losers | 397 / 0 | 507 / 7 (98.6%) |
| Longest / average streak | 397 (still open) / - | 167 / 62 |
| Average per trade after costs (first entry 1 MNQ) | +3.89 points, $7.8 | +11.15 points, $22.3 |
| Tick year only | 0 of 133, +3.88 | 3 of 157, +8.46 |
| Full stop costs | about -383 points, $766 = about 98 average wins | about -843 points, $1,686 = about 76 average trades |

**What limits it**
- Same A rules without the filters: 7 losers of 888, and -1.14 points a trade in the tick year. On the 00:00-06:00 range: 6 of 430, -1.15 a trade. The result depends on the filters found in the search.
- A's stop was almost reached: the worst trade was 174 points against the first entry. With a stop of 150 it has a loser, with 100 it has 6, with 60 and no adds 17.
- 0 of 397 is still compatible with a true loss rate of about 0.75% (95%), before counting the search; A breaks even at about 1%.
- Random entries with the same exits also give long streaks (about 60-200): the wide stop and the adds make most of the streak.
- B with a stop of 300 or 400 gave the same trades; 300 is used because it loses less if it is hit.

**Indicator:** `range_streak.wrun.ts`, for a 1-minute NQ1!/MNQ1! chart on openmarket.xyz (Editor, New indicator, replace everything, Run). It is an indicator and not a
strategy because OpenMarket does not backtest strategies on CME charts. Its card counts only the bars loaded on the chart, starting from 0.
Checked: compiled with the plain AssemblyScript compiler (declarations replaced by stand-ins) and compared with the engine trade by trade on the same bars and dates (`check_indicator.py`):
A 397 of 397 trades, 389 with the same points; B 506 of 507 (the indicator has 3 more), 490 with the same points. The differences are trades where one minute bar does not show what came first and the engine uses ticks or
another rule. NOT run in OpenMarket's own editor (it needs the user's sign-in).

Run: `BT_TMP=<scratch>`; `wide/tickcache.py` first, then `streak_search.py`, `judge.py`, `final.py`, `check_indicator.py`.
