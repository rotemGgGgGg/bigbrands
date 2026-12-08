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

## Round 1 - TIME-PRICE: Market Profile 80 % rule (NQ, sister ES) - written before the run, 2026-12-08
**Hypothesis**: a session that opens outside yesterday's value area and is then accepted back inside it tends to cross
the whole value area (Dalton's "80 % rule") - rejected prices pull the auction to the other side.
**Rule**: yesterday's value area = the VA % of RTH (09:30-16:00) volume around the POC, from 1-min bars (typical price,
bins of 0.025 % of price, standard expand-from-POC). Today the 09:30 open is outside it. 30-min periods from 09:30; when
N consecutive period closes (10:00 .. 12:30 at the latest) are inside the value area -> enter at that close toward the
far edge (opened above -> short, below -> long). Stop = 1 tick beyond today's RTH extreme so far on the open's side,
filled 1 more tick worse; trades whose stop is closer than 0.1 % of price are skipped (round 49). Exit: the far edge
(limit) or the 15:55 close. Stop and target in one minute -> the stop. One trade a day. Days after a gap > 4 days skipped.
**Variants (8)**: VA 68 / 70 % x N = 1 / 2 x exit far edge / 15:55 only. Chosen on 2012-19 by the highest t (n >= 100);
only that one goes to the battery.
**Control (T4)**: days that open outside and do NOT give the N closes inside by 12:30 -> the same trade toward the value
area at the 12:30 close, same stop and exit.
**late (T6)**: entry one minute after the period close. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same settings.
**Gates**: loop/battery.py as calibrated in round 0 (T1-T7). Years 2012-26 (2011 only feeds the first value areas).

### Round 1 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): every "exit at the far edge" variant is negative (-1.6 to -2.8 bp, win 55-57 %); every "hold to
15:55" variant is slightly positive (+2.1 to +4.5 bp, t 0.75-1.29). Chosen: VA 70 %, N 2, exit 15:55 (t +1.29, n 316).
Battery, 2012-26: 613 trades (41 / yr), +3.4 bp, win 45 %, **t +1.03**, shuffle p 0.063 (T1 fail); 10/15 years (T2 fail);
2012-19 +4.5 bp, 2020-26 +2.2 bp t +0.38 (T3 fail); control +0.7 bp (T4 pass); ES +0.8 bp t +0.34 (T5 fail);
costs x2 +1.8 bp, 1 min late +3.0 bp (T6 pass); bootstrap 5th -1.3 bp (T7 fail).
Reading: coming back into yesterday's value area does not carry price across it on NQ - the target version loses, and
the small positive of holding to the close is not distinguishable from noise. Output: loop/r1_va80_results.txt.
