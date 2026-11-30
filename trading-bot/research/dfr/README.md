# DFR — Asia 21:00–00:00 NY range, Fibonacci extensions −1 / −2 / −2.5 / −4
Data: Databento MNQ 1-minute 24h, 2020-01 → 2026-10 (1,656 sessions). Median Asia range 22.6 pts.
Tested (dfr.py → 537,222 simulated trades; analyze.py → 3,582 configurations): fade vs break, upper vs lower, 4 levels,
5 windows (London, pre-market, NY AM, NY PM, all day), 3 stops, 5 targets, 3 range-size filters. TRAIN 2020–23, TEST 2024–26.

Result: no edge.
- Only 9 % of configurations are positive in TRAIN; none has t > 2.5; average −0.27 R (break) / −0.24 R (fade) after costs.
- Even with ZERO costs the best rows are ≈ 0 R (e.g. fade at −2: 49.7 % wins at 1:1, +0.002 R).
- Why it *looks* like it works: the levels are reached often (−1: ~68 % of days, −2: ~49 %, −2.5: ~41 %, −4: ~25 %), so price
  frequently "respects" a level on the chart — but stopping there or breaking through are both a coin flip.

## DFR x AVP zones (dfr_zones.py, NQ 2011-2026, run 2026-11-28)
Question: does a DFR level react differently when it sits inside the blue zone or a VWAP ladder zone (L1/L2/L3)?
Answer: no. Bounce rate at the first touch is 44-57% in every cell, the same as levels in no zone (46-51%).
80 cells tested; 0 positive in 2020-26 with t >= 2 (about 2 expected by chance). Best 2011-19 cell (-2 in L1, fade 1R):
-0.052R -> 2020-26 -0.127R. DFR -1 inside the blue zone bounces slightly LESS (43.8%, n 400) - a weak lean to break
through, too small to pay costs. Fades lose more in 2011-19 because the Asia range was small in points (cost dominates).

## OTE (no zone needed) - first result that holds in both periods (ote_check.py, 2020-2026 only)
Zones add nothing to OTE (ote_zones.py: OTE in no zone is as good as OTE in any zone). OTE itself, strict fills
(2 ticks through the 0.705 limit), 1 pt cost, target B + 0.27 leg, t on DAILY sums:
NY AM 09:30-12:00: 2020-23 +1.04 R/day t 5.03 | 2024-26 +0.66 R/day t 3.80.  NY PM: t 3.93 | 2.87.
Overnight / London ~0 - which is why "first trade of the day" (mostly overnight) was negative.
Not tradeable as is (~9 overlapping trades a day). Next: ote_live.py, one position at a time. Then ES/YM holdout.

## OTE one position at a time (ote_live.py, NQ 2020-2026) - PASSES on NQ
Strict fills (2 ticks through), 1 pt cost, flat 15:45, t on daily sums:
| window | target | 2020-23 n/day win% avgR t | 2024-26 n/day win% avgR t |
|---|---|---|---|
| NY AM 09:30-12:00 | B | 6.2 36.1% +0.116 4.85 | 4.4 33.5% +0.072 2.46 |
| NY AM 09:30-12:00 | ext | 5.6 28.7% +0.117 4.01 | 4.0 27.7% +0.106 3.08 |
| NY 09:30-15:45 | B | 10.9 36.1% +0.093 4.88 | 7.2 35.6% +0.097 3.61 |
| NY 09:30-15:45 | ext | 9.6 29.7% +0.114 4.87 | 6.3 30.5% +0.134 4.33 |
Max drawdown 68-157 R, longest losing streak 14-33. NY AM ext by year: 2020 +353R, 2021 -5, 2022 +436, 2023 -137,
2024 +23, 2025 +108, 2026 +168. Zones (blue/ladder/DFR) add nothing on top.
Next: the same rules, unchanged, on ES / YM / RTY 2020-2026 (never looked at) - EDGE_SYMBOL=ES python dfr/ote_live.py.

## 369 Bias x AVP zones - the user's chain (bias_zones.py --chain, NQ 2020-2026) - FAILS
Rules from the user's 2026-01-02 trade: match = bias line within 15 pt of an AVP zone (zones shown like the indicator,
N = weekday-based sessions), entry on the zone touch, flip at the next unused opposite match, every zone and every bias
line used once a day, ambiguous zones (near a long AND a short bias) ignored. 2026-01-02 reproduces (short +3s, long,
short at "here").
| stop | no-match exit | 2020-23 pts/trade t(d) | 2024-26 pts/trade t(d) |
|---|---|---|---|
| none | 15:55 | -7.41 -2.31 (60% win) | -7.87 -1.40 (63% win) |
| zone | blue | -1.43 -1.23 | +0.86 0.38 |
| bias line | blue | -1.45 -1.11 | -0.34 -0.14 |
| 20 pt | blue | -1.37 -1.19 | +1.55 0.90 |
Controls: fake bias (14:00-14:45) -2.30 pt/trade; zones moved 150-600 pt p = 0.29. Years: 2020 +372, 2021 -395,
2022 -1290, 2023 -481, 2024 -166, 2025 -183, 2026 +42 points. Without a stop it wins 60% but the losers run.

## 16 variations of 369 Bias x zones (bias_ideas.py) + a backtest flaw found and fixed
First run: 5 pt stop / 1:8 looked positive in every idea - AND in every control. Cause: the minute in which a limit filled
was not checked for the stop, so tight stops looked far better than they are. Fixed (a fill minute that also touches the
stop is a loss). After the fix: every idea is ~0 or negative in 2024-26, 0 of 16 ALIVE, real never beats both controls.
The same fix changes nothing in OTE (ote_live.py STRICT gives exactly the same numbers - its stop is 15-25 pt away).
The earlier --spike grid had the same flaw in its 5 pt rows; its verdict (no edge) stands.

## OTE mega test (ote_mega.py, NQ 2020-2026)
PART A: entry 0.79 (stop A, target +0.27) beats 0.705: +0.231R / +0.176R (t 7.30 / 4.72). "Half" stops all fail.
PART B (52 filters vs 300 random filters each): 7 BETTER (chance ~0.5) - all momentum/trend: with VWAP side, with the
day since 09:30, with the 10:00 price, Noise Band agrees, VXN above 1y median, fast retrace, and NO FVG inside the leg.
AVP blue / ladder / DFR / 369 bias overlap all make OTE WORSE.
PART D (one position at a time): no 1-minute FVG in the leg: 2020-23 +0.272R t 7.58 maxDD -35R | 2024-26 +0.306R t 5.46
maxDD -30R, every year positive (base: +0.098 / +0.116, maxDD -151R). Verifying with ote_fvg_check.py (16 FVG definitions).

## 2026-11-29: OTE code audit -> ote_core.py (all OTE numbers above must be re-run)
Two backtest errors found in every OTE script, both in OTE's favour:
1. A bar that reached the limit AND passed the leg origin A in the same minute killed the leg before the fill check, so a
   fill that was stopped at once (typical in spikes) was silently skipped instead of counted as a loss.
2. Legs whose A and B were in the same minute were traded, although the order of high and low inside a bar is unknown.
All OTE scripts now use ote_core.py (scan / exit_trade / base_trade / one_at_a_time); test_ote_core.py checks 21 hand-made
cases (fills, same-bar stop, no target in the fill minute, stop before target, windows, shorts, one leg once, one position
at a time, leg threshold). ote_mega and ote_spike_check give identical trades (cross-check).

## 2026-11-29 (2): where the OTE edge came from (ote_diff.py, user's run)
Old scan +0.109 / +0.107 R -> new scan -0.156 / -0.049 R. Trade by trade:
- 1,970 trades removed: legs whose A and B were in the same minute. They averaged +0.69R / +0.61R (+1,324R in total) -
  a look-ahead artefact (the order of high and low inside one bar is unknown). This was most of the "edge".
- 4,217 trades added: the fill bar also passed A. They average -1.07R.
- 22,163 trades in both: +0.048R (2020-23) / +0.077R (2024-26).
Rule 6 added (a limit only rests on the right side of the market) because part of the added trades had their entry
already crossed when the leg became known. Pre-set verdict: OTE lives only if positive with daily t >= 3 in both periods.
Verdict after the audit (user's run, before rule 6): OTE -0.155R / -0.024R (NY 09:30-15:45, ext), every filter and the
"no FVG" result gone. OTE is closed unless the rule-6 run is positive with daily t >= 3 in both periods (not expected:
the trades in both scans averaged only +0.05R / +0.08R).
FINAL (rule 6 included, user's run): NY 09:30-15:45 ext 2020-23 -0.140R t -8.25 | 2024-26 -0.007R t -0.30.
NY AM ext -0.151 / -0.037. OTE is CLOSED.

## Time-based PDA x AVP (tb_pda.py, 2026-11-28) - DEAD
Sav FX 'Time based PDA' (Focus Day): every same-weekday daily candle is a 'matching' candle (checked on the daily chart).
Prices back-adjusted with the real roll gaps (multi/databento_rolls.py, $0.53) - the user's chart is B-ADJ.
The 'cluster' rule reproduces the user's 2026-10-21 trade exactly (Jun 10 wick, entry 29,854, +1.36R vs his 1.37).
160 settings (pick near/cluster x 200w/52w x 18:00/09:30 x entry x stop x target), 33 unit tests.
Chosen on 2020-23: near, 52w, 09:30, avp entry, candle stop, 15:45 (t 1.86) -> 2024-26 +0.041R t 0.23; no-AVP control +0.113R.
Cluster rows: mostly negative 2020-23 (down to t -3.76), some positive 2024-26 (max t 1.99) = noise across 160 settings.

Re-run 2026-11-29 with the user's wick rule (long only from UPPER wicks below price, short only from LOWER wicks above,
targets from the opposite wick; 38 tests): chosen near/52w/09:30/avp/candle/15:45 (t 0.97) -> 2024-26 +0.031R t 0.10,
no-AVP +0.156R. Still DEAD.

## Time-candle matrix (time_matrix.py, 2026-11-29) - noise
Every 5m / 1m candle pair (A predicts B), same day and yesterday->today, 2.97M pairs; placebo = B from a random day.
|t|>=4 pairs 2012-19, real vs placebo: 5m same 2 vs 2-3, 5m prev 5 vs 0-6, 1m same 70 vs 42-52, 1m prev 79 vs 92-100.
The 1m excess is adjacent-minute reversals (bid/ask bounce, e.g. 23:59->00:00). 2020-26 holdout: same sign 48-60%,
-0.82 to -1.01 pt per trade after 1 pt cost.

## Lookback cycles x AVP (lookback.py, 2026-11-29) - OPEN (version 1 found no edge; more versions to come)
09:30 anchor, marks at T - n x {90m,3h,6h,12h,24h} within 24h/3d/7d, wick rule, proximity 1-3, 4 roles, 290 settings, 20 tests.
Chosen 2020-23: entry+avp / 24h / 24h / prox 1 / next (t 1.54) -> 2024-26 -0.193R t -0.56 (shifted -0.058, no AVP -0.379).
Fading lookback levels loses everywhere (t down to -11.7) and so do the same marks shifted 25-65 min: price runs through
levels (momentum), the cycle times add nothing. A few small cells (n 60-75) look +0.8R in both periods with t ~1: noise.

## PSP (psp.py, psp_factory.py, psp_confirm.py, 2026-11-30) - DEAD
ES = free HistData S&P 500 (multi/histdata_npz.py). v1 at AVP zones: 120 settings, best 2020-23 t 0.38 -> 2024-25 -0.08R.
Factory 405 combos (location x PSP x confirm x window x target) + null factory (ES from random days): best real t 1.69 vs
best null t 2.14; 0 combos t>=2 in both periods. Leads fixed and run on unseen 2012-19 (20 null runs):
A any/1PSP/EMA/AM/15:45 -0.109R t -2.15 (no PSP -0.074, p 0.85); B asia/2PSP/EMA/AM/3R -0.063R (no PSP -0.020, p 0.35).

## AVP x TIME map (`avp_time.py`, tests `test_avp_time.py` 21/21)
Every touch of every AVP zone (blue, L1-L3) by 30-min slot x first/repeat x horizon 15/30/60/120m; direction chosen on
2012-19 (|t| >= 3, n >= 80), kept only if 2020-26 has the same sign and is positive after 1 pt cost. Null = zones moved
+/-0.25-0.75 S each day. Bugs caught before any real run: zone names, cost charged before the direction (gave 'follow'
cells free +1 pt: 113 fake survivors on random data). Random-walk data after the fixes: 0-1 cells, 0 kept.
Result: pending (run on the user's PC).

### AVP x TIME result (user's PC, 2012-2026)
Map: REAL 4 cells |t|>=3 / 4 kept vs NULL 4,4,6 / 2,1,4 kept -> the map as a whole is NOT above luck.
One cell held: FIRST L3 touch 09:30-09:59 -> FOLLOW (120m: 2012-19 t 3.83 n 204; 2020-26 t 3.42, +34 pts n 129).
Confirmation of that single lead: `avp_l3_open.py` (40 nulls with levels at the same distance from VWAP, years, exits).
Result `avp_l3_open.py`: 120m 2020-26 +34.2 pts, t 3.32, 7/7 years positive; 40 nulls mean t +1.52, best +3.56 -> p 0.03.
Caveat: 2020-26 was also used by the map to KEEP the cell, so it is not clean out-of-sample; null mean +1.52 says most
of it is 'far from VWAP at the open -> momentum'. Clean test on unused data: `avp_l3_unseen.py` (NQ < 2012, ES proxy).
Result `avp_l3_unseen.py` (frozen rule, unused data): NQ 2011 20 trades -5.72 pts t -1.51; ES proxy 2010-25 137 trades
-0.90 pts t -0.67, null mean -0.63 -> p 0.53, years +7/-9. FAIL. Loophole left: ES proxy uses a time-weighted 'VWAP'.

## TIME LAB (`time_lab.py`, tests `test_time_lab.py` 19/19)
The time-based-candle theory widened into 4 families, ~9,200 one-trade-a-day cells, values in bps of price:
F1 memory (same time slot yesterday / last week / last 5 days -> today's candle), F2 shape (direction, close location,
wicks of the candle at time A -> 15m..15:45 after), F3 levels (yesterday's / last week's same-time high-low touched at the
same time -> bounce/through, plus a magnet test vs placebo levels), F4 break (first break of the time candle's range ->
follow/fade). Chosen 2012-19, judged 2020-26, 3 nulls per family. Random walk: real = null; planted effect: found.
Result (user's PC, 9,176 cells): chosen/kept/STRONG  F1 1/0/0 (null 0/0/0 x3), F2 8/4/0 (null 7/2/0, 8/2/1, 3/1/0),
F3 4/3/0 (null 2/1/0, 0, 0), F4 0/0/0. ZERO strong cells; every kept cell has 2020-26 t < 1. Cost-free: F1 11/1 and F4
12/2 vs null ~5/0 and ~2/0 -> faint real structure (same-slot memory, range breaks) but far smaller than 1 pt cost.
Magnet 5.54% vs placebo 5.20% (placebo shift also moves levels slightly farther, so not clean). Verdict: no tradeable edge.

## LOOP round 1 - `tb_trader.py` (tests 13/13): Time-based PDA traded like a discretionary trader
Wait for a 5-min reaction candle that tags a same-weekday wick zone and closes back out; any zone, any time in the
window; confluence score (# candles tagged), AVP overlap, hours (London / NY AM / all), day-side bias; target next
time-based level >= 1R / 2R / 3R / 15:45. 144 combos, chosen 2012-19, judged 2020-26, control = random other weekday.
Random walk: 0 combos with t >= 2 in both periods. Result: pending.
Round 1 result (user's PC): best 2012-19 combo t 0.17 (nothing works even in-sample); 2020-26 chosen -0.586R t -3.52.
0 combos with t >= 2 in both periods (control 0). NO EDGE. Fixed after the run: the other-weekday control got
yesterday's candle (1-4 days old) while the real weekday's youngest is 7 days - controls now skip candles < 5 days.
A paired 'real vs 4 other weekdays' test was built and dropped: on random data its % ranged 32-67% (the 144 combos
share trades), so it could not decide anything. Round 2 = `tb_trader.py --day` on the user's own trades, to check the
code sees what the user sees.
Round 2 (`--day 2026-10-21`): the code SEES the user's trade - 01:35 LONG 29,853.50 from the Jun 10 / Jul 8 candles (user:
01:30, 29,854.75, same candles); its later 'next level' 30,078.00 = the user's target 30,077.25. Differences: the code's
stop is the reaction low (29,836) vs the user's below the whole candle zone (29,693.25); its first 'next level >= 1R' is
29,914.50 (the user skipped it); and it sees ~38 signals a day - 396 zones from 198 Wednesdays cover almost every price,
and an AVP zone overlaps almost every signal (the AVP filter is nearly always true). Open question to the user: does the
indicator show every candle of 200 weeks, or only zones price has not traded through since (unmitigated)?
User: all 200 weeks of zones stay on the chart; the trader picks by eye.
## LOOP round 3 - `tb_cluster.py` (tests 9/9): the user's eye = clusters
Level = near edges of >= k different same-weekday candles within tol pt (the 10-21 trade: Jun 10 + Jul 8). Stop beyond the
far edge of the cluster's wick zones (the user), target = next opposite cluster >= 1R (the user) / 2R / 15:45; touch or
reaction entry; London / NY / all; k 2-3, tol 5/10/20. 216 combos (180 valid), control = other weekday (fair age).
Random walk: 0 combos with t >= 2 in both periods. Result: pending.
Round 3 result: the code now sees the user's 10-21 entry and stop (level 29,851.38 n2, stop 29,681.25 vs the user's
29,854.75 / 29,693.25) but NOT the target (no short cluster above; the user's 30,077.25 is not a 2-candle cluster).
Factory: best 2012-19 t 1.22 (2/10/react/zone/15:45/NY), 2020-26 +0.092R t 0.73 (n 123) vs other weekday -0.131R.
0 combos with t >= 2 in both periods (control 0). k=3 levels are too rare after 2020 (n < 30). NO EDGE.
User: 'the target was a time-based level for shorts' (a single lower wick). With the wide zone stop (161 pt) the first
lower wick >= 1R above the entry on 10-21 is 30,078 -> R:R 1.37, exactly the user's trade.
## LOOP round 4 - `tb_cluster.py` target 'wick' (tests 10/10): cluster entry + zone stop + next single opposite wick >= 1R
Round 4 result: the user's exact rule reproduces 10-21 (+1.32R vs the user's 1.37). Over 14 years: best wick-target
combo (2/10/react/zone/wick/NY) 2012-19 +0.046R t 0.85, 2020-26 +0.051R t 0.60 (n 123) vs other weekday -0.139R.
0 combos t >= 2 in both periods. NO EDGE - but in the top rows the real weekday is above the control every time (small).
## LOOP round 5 - `tb_refine.py` (tests 13/13): the user's base + entry (touch/react/MSS/FVG/OTE) x filter (EMA, bias,
AVP near the level, calm/wild yesterday) x window; 90 combos, chosen 2012-19, control other weekday. Result: pending.
Round 5 result: best 2012-19 combo (react/none/NY) t 0.86 -> 2020-26 -0.011R t -0.16 vs other weekday -0.017R.
0 combos t >= 2 in both periods (control 0). The real-vs-other-weekday gap of round 4 is gone. NO EDGE.
Loop so far (rounds 1-5, ~650 combos of the user's time-based rule, incl. the exact rule that reproduces 10-21):
nothing reaches t 1.3 even on the years it was chosen on.
