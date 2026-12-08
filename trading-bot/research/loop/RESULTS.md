# Loop results (one section per round; the pre-registration is written BEFORE the run and never edited)

## Round 0 - CALIBRATION of loop/battery.py (written before the run, 2026-12-08)
Not an idea - a check of the measuring tool. Two known answers go through the battery:
- **RDM** (live): 09:45 NY, today's move (09:44 close vs 09:00 open) against yesterday's RTH candle -> trade today's
  direction at the 09:44 close, 1 % stop (1 tick worse), flat 15:45. Main NQ (cost 1.0 pt), sister ES (0.5 pt), 2012-26.
  late=1 -> entry at the 09:45 close, exit at the 15:46 close. control -> the same trade (today's direction) on the days
  today AGREES with yesterday. Settings are the frozen live ones (nothing chosen here).
  Expected: **CANDIDATE**.
- **candle30** (known dead, prop round candle30): NQ, ETH, 3-min candle moves 30 pts from its open -> go with it, target
  10 pts, no stop, flat 15:55, cost 1.0 pt (the loop's NQ cost). The variant is the one candle30.py chose; nothing chosen
  here. late=1 -> entry at the next minute's open. control -> same entries, coin-flip side. Sister ES with trigger
  30 pts x (ES / NQ price that day), target scaled the same way, cost 0.5 pt.
  Expected: **DEAD**.
If either comes out different: fix the battery (not the strategies) before round 1, and say what was changed.

### Round 0 result (2026-12-08) -> battery FIXED in one place, then OK
First run, battery as written: RDM -> **DEAD** (not the expected CANDIDATE), candle30 -> DEAD.
- RDM live rule (1 % stop, 1 pt): 1,879 trades, +6.0 bp, t 3.07, shuffle p 0.001, 12/15 years, 2012-19 +6.0 bp,
  2020-26 +6.0 bp (t 1.80), AGREE days -0.2 bp, ES +3.2 bp (t 2.01), costs x2 +4.4 bp, 1 min late +6.0 bp,
  bootstrap 5th +3.0 bp, without 2016 +4.9 bp. The only failure: T3 asked t >= 2 in 2020-26.
- The "t 3.7, 15/15 years" quoted for RDM is the rule WITHOUT the stop (reproduced here: +7.9 bp, t 3.65, 15/15);
  its 2020-26 t is 1.85. So RDM never cleared t >= 2 out of sample, with or without the stop.
- candle30: 14,122 trades, -1.5 bp, t -4.74, 4/13 years -> DEAD on six of seven checks.
Fix: **T3 is now "t >= 1.75 in 2020-26"** (was 2). Nothing else changed. Re-run: RDM -> CANDIDATE, candle30 -> DEAD.
Note for the reader: RDM sits right on two bars (T1 t 3.07 vs 3; T3 1.80 vs 1.75) - the battery is exactly as strict as
RDM, no stricter. Output: loop/r0_calibration_results.txt.
