# HOD / LOD stage 2 — pre-registration

Written 18 Dec 2026, **before** any run of stage 2 on real data. Spec: `PROMPT_STAGE2.md`. Code: `stage2.py`.

**Code hash (sha256, line endings ignored): `34c5a7222b4e411431fbfed2e219380564720c4baeee50e2b88a6681b1a57690`**

`stage2.py` checks its own hash against this file and refuses to run if they differ. It also refuses to run if
`RESULTS_STAGE2.md` already exists, so the registered test runs once.

## What has been seen before registering
- Stage 1 results (`RESULTS.md`) on real data, 2011-2026. Every period in this test was already seen there, so the
  backtest is a filter, not proof.
- `stage2.py` was run only on **fake data** (fake5, every 3rd day) to check that the engine works: causality 273/273;
  the fake verdict was "dead", as expected on data with no structure. Stage 2 has not been run on real data.

## Decisions the spec left open (fixed now)
1. **Sweep:** stage 1's definition, unchanged: up-sweep = high ≥ level and the previous close < level (touch counts);
   down-sweep = low ≤ level and the previous close > level.
2. **Levels:** stage 1's. 09:30 open = open of the 09:30 minute, live from 09:31, sweepable from either side.
   ON high / low = high / low of 18:00-09:29, live from 09:30. ON high can only be swept upward (→ short), ON low only
   downward (→ long).
3. **"First sweep only":** the first crossing after the level goes live. If that first crossing is before 09:35 or at
   11:00 or later, the level gives no event that day. A later crossing does not count.
4. **Window:** the sweep minute is 09:35:00-10:59 (session minutes 935-1019).
5. **Reclaim:** the 5m candles are the clock-aligned ones (09:35, 09:40, …). The sweep's 5m candle and the next two.
   The first of them whose close is back on the original side of the level is the reclaim candle.
6. **Entry:** market at the close of the reclaim candle (the close of its last minute). Trade management starts
   from the next minute.
7. **Stop:** long → the lowest low from the sweep minute through the reclaim candle, minus 2 ticks; short → the
   highest high plus 2 ticks. If the distance is < 0.10 ATR it is widened to 0.10 ATR. If it is > 0.35 ATR the event is
   skipped: no trade, and a later event the same day may still enter.
8. **One trade a day:** the event with the earliest entry minute. Same minute: 09:30 open, then ON high, then ON low.
9. **Exit:** first of stop or target from the minute after entry; flat at the 15:55 price (close of the 15:54 minute).
   Stop and target in the same minute: stop (conservative, primary); target (optimistic, reported).
10. **Costs:** 0.87 points a trade (primary), 1.5 (stress), converted to R with the trade's stop distance.
11. **Shifted twins:** the three levels moved by −0.5 / −0.25 / +0.25 / +0.5 ATR, the same engine, its own one trade a
    day. "Twins avg R" = the mean of the four.
12. **Coin side:** the same trades (same entry, same stop distance), side chosen by a fair coin. Reported as the exact
    expectation: the mean of the long and the short outcome of each trade (no random draw).
13. **Random walk:** stage 1's walk (U-shaped volatility, seed 3), with the same engine and its own shifted twins.
    Criterion 2 compares (real − twins) with (walk − walk twins), per period.
14. **t:** mean / (sample std / √n) of the net R of all trades. **Max drawdown:** of cumulative net R.
15. **Causality:** 300 random real trades (or all, if fewer) rebuilt from data cut after the entry minute: level,
    side, sweep minute, entry minute, entry, stop and distance must be identical.
16. **Periods:** stage 1's: 2011-19, 2020-22, 2023-24, 2025-26, by the session date.

## Success criteria (copied from the spec; primary = 3R, conservative, cost 0.87)
All five must hold, or the result is **dead**, with no variations:
1. Net avg R > 0 in at least 3 of 4 periods.
2. Beats the shifted twins, walk-corrected, in at least 3 of 4 periods.
3. Beats the coin side in at least 3 of 4 periods.
4. t ≥ 2 on the whole sample.
5. Overall mean > 0 at 1.5 points of cost.

## If it passes
Freeze the code (this hash), and run a paper forward test from **21 Dec 2026** with exactly this code, until 60 trades
or 6 months, whichever comes **last**. Only the forward result counts as proof.
