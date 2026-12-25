# Day Odds Map

Our own map of where the day's high and low end up. Day = 18:00 to 17:00 New York. Fitted on 2011-2019, judged on 2020-2026 (NQ, ES, gold spot).
Shipping line distances use the last 750 days; the walk-forward test of that same recipe is what is reported.

| Question | Answer | File |
|---|---|---|
| Do the lines hold as often as they say? | Yes: 50/64/80/88 held 51/64/79/88 % (NQ high side), others within 2 points | `pinefit.txt` |
| The seller's recipe with our best guess of its sigma | 80 line holds 75-78 % on NQ and ES, 73 % on gold's high side; 88 line 81-85 % | `levels.txt` |
| Is the day's high / low already in? (live) | Says 75 %, happens 74 %; same at every step from 5 to 98 % | `live_*.txt`, `pinefit.txt` |
| What colours the seller's candles? | Distance of the close from its 50-candle average, in standard deviations (about 2 and up). Separation 0.988 on 5 charts. Not volume (0.73) | `../colour.txt` |
| Do coloured candles, big volume, sweep + reclaim, or his zones change the odds? | No. After distance, time and today's range nothing repeats in both periods | `live_*.txt` |
| Can the lines be traded? | Against the move: no. With the move after the NQ 80 line: +7.2 points on 2020-2026, but weak before 2020 (t 1.5) and not on ES or gold | `trade_*.txt` |
| The seller's exact sigma | Not found. On 29 Sep two of his own charts show different values (333 and 503), so it depends on the chart. On 2 Oct (jobs report) it doubles to about 530 | `../pixels.txt`, `../sigma_hunt.txt` |

- `makepine.py` writes `daymap.pine` (Pine v5) from `pine_*.json`. Lines use finished daily bars only, so they are identical on every intraday chart.
- The volatility formula was replayed step by step in Python and matches. The Pine file has NOT been compiled in TradingView yet.
- The December 2027 Fed date is missing from the list: it could not be confirmed. The other 2027 dates came from a partly read page.
- `XAUUSD.npz` is stamped New York clock + 5 h all year, not real UTC: the jobs report lands on 09:30 in summer if read as UTC. `core.py` corrects it. Older gold studies that read it as UTC may be one hour off in summer; not checked.
