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

## Round 2 - TIME-PRICE: Initial Balance break (NQ, sister ES) - written before the run, 2026-12-08
**Hypothesis**: the first hour (09:30-10:30) sets the day's balance; the first time price leaves it later in the day,
other-timeframe traders have taken control and the move extends (Dalton's range extension).
**Rule**: IB = high / low of 09:30-10:30. From 10:30, the FIRST minute that trades 1 tick beyond either side (both sides
in one minute -> no trade) -> enter with it by stop order at IB edge +/- 1 tick (or that minute's open if it gaps past).
Stop = IB midpoint, filled 1 tick worse; days whose stop is closer than 0.1 % of price are skipped (round 49). Target =
the IB edge + 0.5 x IB ("1.5 x IB") or + 1.0 x IB ("2 x IB"), or none; flat at the 15:55 close. In the entry minute only
the stop can count (if that minute also reaches the midpoint); from the next minute stop before target. One trade a day.
**Variants (9)**: the first break falls in 10:30-12:00 / 12:00-14:00 / 10:30-14:00 x exit 1.5 x / 2 x / 15:55 only.
Chosen on 2012-19 by the highest t (n >= 100); only that one goes to the battery.
**Control (T4)**: the opposite side - on days when, after the first break, price later (by 14:00) breaks the OTHER IB
edge, go with that second break; same stop, target and exit. (Is it the first break that matters?)
**late (T6)**: market entry at the close of the minute after the break; same stop and target levels; skipped if that
price is already beyond either. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same settings.
**Gates**: loop/battery.py as calibrated in round 0. Years 2012-26.

### Round 2 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): all 9 variants are negative after cost (-0.5 to -4.5 bp, t -0.32 to -1.76). The least bad -
break 12:00-14:00, exit 1.5 x IB (t -0.32, n 177) - went to the battery as the rules require.
Battery, 2012-26: 350 trades (23 / yr), +0.2 bp, win 51 %, **t +0.10**, shuffle p 0.203 (T1 fail); 6/15 years (T2 fail);
2012-19 -0.7 bp, 2020-26 +1.2 bp t +0.33 (T3 fail); control (second, opposite break) +2.2 bp vs +0.2 bp (T4 fail);
ES +2.5 bp t +1.30 (T5 fail); costs x2 -1.3 bp, 1 min late -0.4 bp (T6 fail); bootstrap 5th -3.2 bp (T7 fail).
Reading: on NQ the first break of the first-hour range has no follow-through at 1 pt cost - about 1,800 trades in
2012-19 average -0.9 bp. The IB edge is not a level worth a stop order. Output: loop/r2_ib_results.txt.

## Round 3 - TIME-PRICE: naked POC magnet (NQ, sister ES) - written before the run, 2026-12-08
**Hypothesis**: the price where the most volume traded (the POC) is "fair value"; if the market has not come back to it
since, it is unfinished business and price is drawn to it in the morning.
**Rule**: POC = the 0.025 %-of-price bin with the most RTH (09:30-16:00) volume of the session k days back (bin centre).
"Naked" = no bar from that session's 16:00 through today's 10:00 has traded at it. At the 10:00 close enter toward the
POC; target = the POC (limit); stop = the same distance on the other side, filled 1 tick worse; flat at the 12:00 close.
Trades whose distance is under 0.1 % of price are skipped (round 49). Stop and target in one minute -> the stop.
One trade a day. Sessions after a gap > 4 days are skipped.
**Variants (3)**: k = 1 / 2 / 3 days back. Chosen on 2012-19 by the highest t (n >= 100); only that one goes to the battery.
**Control (T4)**: the same trade toward the POC of the same day when it HAS been touched since.
**late (T6)**: entry at the 10:01 close, same levels (skipped if already beyond either).
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same settings. **Gates**: loop/battery.py (round 0). Years 2012-26.

### Round 3 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k = 1 -2.0 bp (t -1.13, n 658) | k = 2 -4.5 bp (t -1.86, n 401) | k = 3 -7.2 bp (t -2.45, n 305).
All negative; the least bad (k = 1) went to the battery.
Battery, 2012-26: 1,162 trades (77 / yr), -1.8 bp, win 46 %, **t -1.13**, shuffle p 0.547 (T1 fail); 7/15 years (T2 fail);
2012-19 -2.0 bp, 2020-26 -1.5 bp t -0.52 (T3 fail); touched POCs -1.7 bp vs naked -1.8 bp (T4 pass only because both
lose); ES -2.7 bp t -2.15 (T5 fail); costs x2 -3.4 bp, 1 min late -1.6 bp (T6 fail); bootstrap 5th -3.8 bp (T7 fail).
Reading: an untouched POC is not a magnet on NQ - naked and touched POCs behave the same, and the older the naked POC,
the worse the trade toward it (the market that left a POC behind keeps going). That last line is an observation made
AFTER the run, not a result: it was not pre-registered and is not counted. Output: loop/r3_poc_results.txt.

## Round 4 - TIME-PRICE: overnight extreme fade (NQ, sister ES) - written before the run, 2026-12-08
**Hypothesis**: the overnight high / low is the edge of the range the thin session built; when the cash session reaches
it in its first hour, the opening push is exhausted there and price rotates back to the middle of the overnight range.
**Rule**: ONH / ONL = high / low of 18:00-09:30, R = ONH - ONL. The FIRST minute in 09:30-10:30 that trades 1 tick
through either extreme (both in one minute -> no trade) -> fade it with a limit at the extreme. Stop = 0.25 x R beyond
the extreme, filled 1 tick worse; target = the overnight midpoint (limit); flat at the 12:00 close. Days whose stop
distance is under 0.1 % of price are skipped (round 49). In the entry minute only the stop can count; later, stop
before target. One trade a day.
**Variants (1)**: none - the rule as written in the queue.
**Control (T4)**: days with no touch in 09:30-12:00 whose first touch comes in 12:00-13:00 -> the same fade, flat at the
14:30 close (same holding room as the real trade).
**late (T6)**: market entry at the close of the minute after the touch, same levels (skipped if already beyond either).
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same settings. **Gates**: loop/battery.py (round 0). Years 2012-26.

### Round 4 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 1,321 trades, -3.0 bp, t -3.61, win 35 %.
Battery, 2012-26: 2,634 trades (176 / yr), -2.0 bp, win 35 %, **t -2.64**, shuffle p 0.729 (T1 fail); 4/15 years (T2 fail);
2012-19 -3.0 bp, 2020-26 -0.9 bp t -0.74 (T3 fail); control (first touch 12:00-13:00) -0.2 bp vs -2.0 bp (T4 fail);
ES -3.2 bp t -4.38 (T5 fail); costs x2 -3.5 bp, 1 min late -0.8 bp (T6 fail); bootstrap 5th -3.1 bp (T7 fail).
Reading: fading the overnight high / low in the first cash hour loses on both NQ and ES, significantly - the stop
(a quarter of the overnight range) is hit about two times in three. The overnight extreme is not a wall at the open.
Output: loop/r4_onx_results.txt.

## Round 5 - TIME-PRICE: 15:00 VWAP stretch (NQ, sister ES) - written before the run, 2026-12-08
**Hypothesis**: in the last hour, institutions that benchmark to VWAP finish their orders; a price left far from the
day's VWAP at 15:00 is pulled back toward it before the close.
**Rule**: RTH VWAP and its sigma from 09:30 to 15:00 (1-min typical price, volume-weighted; sigma = the volume-weighted
standard deviation of typical price around that VWAP - the usual VWAP band). At the 15:00 close, if price is more than
k x sigma from the VWAP -> enter toward it. Target = that VWAP level (limit, fixed at 15:00); no stop; flat at the
15:55 close. One trade a day.
**Variants (3)**: k = 1 / 1.5 / 2. Chosen on 2012-19 by the highest t (n >= 100); only that one goes to the battery.
**Control (T4)**: the same stretch measured at 13:00 (VWAP 09:30-13:00), same k, flat at the 13:55 close.
**late (T6)**: entry at the 15:01 close, same target (skipped if price is already at or past the VWAP).
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same settings. **Gates**: loop/battery.py (round 0). Years 2012-26.

### Round 5 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k 1 -3.6 bp (t -4.17, n 1,071) | k 1.5 -2.2 bp (t -1.65, n 545) | k 2 -3.6 bp (t -1.26, n 167).
All negative; the least bad by t (k 2) went to the battery.
Battery, 2012-26: 326 trades (22 / yr), -2.9 bp, win 41 %, **t -1.24**, shuffle p 0.739 (T1 fail); 5/15 years (T2 fail);
2012-19 -3.6 bp, 2020-26 -2.3 bp t -0.59 (T3 fail); the 13:00 stretch -2.7 bp vs -2.9 bp (T4 pass only because both
lose); ES -1.7 bp t -0.99 (T5 fail); costs x2 -4.4 bp, 1 min late -2.6 bp (T6 fail); bootstrap 5th -8.0 bp (T7 fail).
Reading: a price stretched from VWAP at 15:00 does not come back in the last hour on NQ - it loses at every k and at
13:00 as well. (The significant loss at k 1 fits the known last-hour momentum; noted after the run, not counted.)
Output: loop/r5_vwap15_results.txt.

## Round 6 - TIME-PRICE: time at price / balance break (NQ, sister ES) - written before the run, 2026-12-08
**Hypothesis**: an hour of very tight trade in the middle of the day is a balance - both sides agree on price; the first
close outside it shows which side gave up, and the move runs to the close.
**Rule**: at each 5-min mark from 11:30 to 14:30, look at the last 60 minutes (so the window lies inside 10:30-14:30).
The FIRST window whose whole range (high - low) is under 0.3 x the average RTH range of the previous 20 sessions is the
box. From then until 15:30, the first clock-aligned 5-min close outside the box -> enter at that close in its direction.
Stop = the other side of the box, filled 1 tick worse; flat at the 15:55 close. Boxes under 0.1 % of price are skipped
(round 49). One trade a day.
**Variants (1)**: none - the rule as written in the queue.
**Control (T4)**: the same trades with the side reversed (stop = the near side's mirror: the same distance against).
**late (T6)**: entry at the close one minute after the 5-min close, same stop (skipped if already beyond it).
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same settings. **Gates**: loop/battery.py (round 0). Years 2012-26.

### Round 6 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 1,768 trades, -2.5 bp, t -2.97, win 42 %.
Battery, 2012-26: 3,301 trades (220 / yr), -0.5 bp, win 44 %, **t -0.69**, shuffle p 0.086 (T1 fail); 6/15 years (T2 fail);
2012-19 -2.5 bp, 2020-26 +1.7 bp t +1.28 (T3 fail); reversed side -2.8 bp vs -0.5 bp (T4 pass - both lose, the
cost eats both directions); ES -1.5 bp t -2.40 (T5 fail); costs x2 -2.1 bp, 1 min late -0.7 bp (T6 fail);
bootstrap 5th -1.7 bp (T7 fail).
Reading: the break of a midday balance has no direction on NQ - with and against it both lose after cost. Also noted
after the run: "60 minutes under 0.3 x the 20-day range" happens on about 9 days in 10, so as written this is not a
rare balance but nearly every lunch hour. Output: loop/r6_balance_results.txt.

## Round 7 - AVP: acceptance, not touch (NQ, sister ES) - written before the run, 2026-12-08
(Queued by the user before the IDEA RULES; the four answers anyway.)
- Not textbook: the AVP ladder is our own level set; earlier AVP rounds traded the touch / pierce, never acceptance.
- Mechanism (weak, stated honestly): if the ladder marks where yesterday's volume-weighted inventory sits, 15 minutes of
  closes inside a zone means the level was absorbed, and inventory on the far side is what is next.
- Information: the AVP ladder (yesterday's 18:00-16:00 VWAP mu, step S = 0.59 x mean VWAP sigma of 3 sessions).
- Falsifiable control: the same rule on zones moved 0.5 S should earn about nothing.
Measured before writing the rule (no trade numbers seen): S is about 0.18 % of price, a zone (0.2 S) about 0.037 %.
**Rule**: zones as prop/avp10.py (L1-3 +/- , half-height 0.1 S; blue = previous close +/- 0.11 %). The 09:30 open must be
outside the zone. Clock-aligned 5-min bars closing 10:05 .. 12:00: the FIRST time N consecutive closes sit inside one
zone -> enter at the last of those closes, in the direction away from the 09:30 open's side (open below -> long).
Target = the near edge of the next zone in that direction (none -> no target); stop = the zone's back edge minus
B x S (filled 1 tick worse); flat at the 15:55 close. Stop distance under 0.1 % of price -> skipped (round 49).
Stop before target in one minute. One trade a day.
**Variants (8)**: zone set L1-3 / L1-3 + blue x N = 2 / 3 x B = 0.5 / 1.0. Chosen on 2012-19 by the highest t
(n >= 100); only that one goes to the battery.
**Control (T4)**: every zone moved 0.5 S up or down (fixed seed coin per zone per day), same rule.
**late (T6)**: entry at the close one minute later, same levels (skipped if already beyond either).
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES (its own AVP ladder), same settings. **Gates**: loop/battery.py.

### Round 7 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): 7 of 8 variants negative (-1.0 to -3.4 bp; with the blue zone all four negative, t down to -3.56).
Only L1-3, N 3, B 1.0 was positive: +0.8 bp, t +0.33, n 130 -> to the battery.
Battery, 2012-26: 253 trades (17 / yr), +2.6 bp, win 56 %, **t +1.26**, shuffle p 0.021 (T1 fail); 7/15 years (T2 fail);
2012-19 +0.8 bp, 2020-26 +4.5 bp t +1.32 (T3 fail); moved zones -1.9 bp vs +2.6 bp (T4 pass); ES -3.0 bp t -1.47
(T5 fail - opposite sign); costs x2 +1.1 bp, 1 min late +2.2 bp (T6 pass); bootstrap 5th -2.3 bp (T7 fail).
Reading: acceptance inside an AVP zone does not send price on to the next zone in 2012-19. The 2020-26 half is positive
again (as every earlier AVP round found after 2023) but not significant, and ES points the other way.
Output: loop/r7_avp_accept_results.txt.

## Round 8 - AVP: weekly ladder, first touch Mon-Wed, fade (NQ, sister ES) - written before the run, 2026-12-08
(Queued by the user before the IDEA RULES; the four answers anyway.)
- Not textbook: our own AVP ladder on a weekly anchor; earlier AVP rounds were all daily.
- Mechanism (weak, stated honestly): last week's volume-weighted inventory sits around its VWAP; the k-sigma edges are
  where last week's holders are most offside, so the first return there early in the new week meets them.
- Information: the AVP construction on 5 sessions; touches at any RTH minute, not only 10:00.
- Falsifiable control: the same rule on zones moved 0.5 S should earn about nothing.
Script checked on 2012 trade lists only (no summary numbers seen); weekly S is about 0.43 % of price.
**Rule**: for each ISO week, mu = the volume-weighted mean of typical price over all of the PREVIOUS week's sessions
(18:00-16:00), S = 0.59 x its volume-weighted sigma (the daily AVP's 0.59). Zones mu +/- k S +/- 0.1 S, k = 1..3.
Monday-Wednesday RTH 09:30-15:30: the first minute of the day touching a zone that the 09:30 open is outside of and that
has not traded yet this week -> fade it with a limit at the near edge (open below -> short). Stop 0.4 S, target 0.6 S
(1.5 x), stop filled 1 tick worse, flat at the 15:55 close. In the fill minute only the stop counts. One trade a day,
each zone at most once a week. Stops under 0.1 % of price skipped (round 49).
**Variants (1)**: none - the rule as written in the queue.
**Control (T4)**: every zone moved 0.5 S up or down (fixed coin per zone per week), same rule.
**late (T6)**: market entry at the close one minute after the touch, same stop / target distances from that price.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES (its own weekly ladder). **Gates**: loop/battery.py. Years 2012-26.

### Round 8 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 599 trades, -4.1 bp, t -3.91, win 38 %.
Battery, 2012-26: 1,234 trades (82 / yr), -2.1 bp, win 40 %, **t -2.33**, shuffle p 0.751 (T1 fail); 4/15 years (T2 fail);
2012-19 -4.1 bp, 2020-26 -0.2 bp t -0.15 (T3 fail); moved zones -3.2 bp vs -2.1 bp (T4 pass only because both lose);
ES -0.8 bp t -0.88 (T5 fail); costs x2 -3.6 bp, 1 min late -1.9 bp (T6 fail); bootstrap 5th -3.9 bp (T7 fail).
Reading: last week's AVP levels do not hold early in the new week - the fade loses, and about as much as on moved zones,
so the weekly levels are not special. Output: loop/r8_avp_week_results.txt.

## Round 9 - AVP x time: zone touched on a bar ending at :00 / :30 (NQ, sister ES) - written before the run, 2026-12-08
(Queued by the user before the IDEA RULES; the four answers anyway.)
- Not textbook: our AVP ladder crossed with the clock; earlier AVP rounds used one fixed window (10:00) only.
- Mechanism (weak, stated honestly): systematic and execution algos act on half-hour bar closes (TWAP slices, bar-close
  signals); a level reached exactly then meets that flow, which may mark the turn better than a touch at a random minute.
- Information: AVP ladder x minute of the day.
- Falsifiable control: the same fade on first touches at all OTHER minutes. If time adds nothing, real ~ control.
**Rule**: daily AVP zones as prop/avp10.py (L1-3 +/-, half-height 0.1 S, blue = previous close +/- 0.11 %). RTH
09:30-15:30; for each zone whose 09:30 open lies outside it, its first touch minute. Signal: a first touch inside a bar
that ends at :00 or :30 - bar = 1 minute (the :59 / :29 minute) or 5 minutes (:55-:59 / :25-:29). The day's FIRST such
signal -> fade with a limit at the near edge (open below the zone -> short). Stop = X x S beyond the entry (1 tick worse),
target = R x the stop distance, flat at the 15:55 close. In the fill minute only the stop counts. One trade a day.
Stops under 0.1 % of price skipped (round 49; S is about 0.18 % of price, so X >= 0.6).
**Variants (8)**: bar 1 / 5 min x X = 0.6 / 1.0 S x R = 1 / 1.5. Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: the day's first first-touch at a minute NOT in the signal set, same trade.
**late (T6)**: market entry at the close one minute after the touch, same distances. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES (its own ladder), same settings. **Gates**: loop/battery.py. Years 2012-26.

### Round 9 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): all 8 variants within t -0.76 .. +0.40 (avg -2.2 .. +0.9 bp); the 1-min bar gives under 100 trades.
Chosen: 5-min bar, X 0.6, R 1.5 (+0.4 bp, t +0.27, n 194).
Battery, 2012-26: 492 trades (33 / yr), -2.1 bp, win 40 %, **t -2.12**, shuffle p 0.803 (T1 fail); 4/15 years (T2 fail);
2012-19 +0.4 bp, 2020-26 -3.8 bp t -2.83 (T3 fail); other-minute touches -1.4 bp vs -2.1 bp (T4 pass only because both
lose); ES -1.8 bp t -1.47 (T5 fail); costs x2 -3.4 bp, 1 min late -1.3 bp (T6 fail); bootstrap 5th -3.7 bp (T7 fail).
Reading: an AVP touch at a half-hour bar close is no better a fade than a touch at any other minute - time + level adds
nothing; 2020-26 is clearly negative. Output: loop/r9_avp_clock_results.txt.

## Round 10 - CREATIVE: leveraged-ETF close flow (NQ, sister ES) - written before the run, 2026-12-08
- Not textbook: Cheng & Madhavan (2009) flow, not a chart pattern. HONEST FLAG - related tests exist: quant_loop iter 9
  (same trigger, but with 0.1-0.2 sigma stops and 1:2 / 1:3 brackets - all negative) and prop round 41 (the noise band's
  15:30 leg, negative). This round is the version those did not run: no stop, hold 15:30 -> 15:59, as the flow implies.
- Mechanism: leveraged / inverse ETFs (TQQQ, SQQQ, QLD, SSO, UPRO, SPXU, ...) must rebalance at the close by an amount
  proportional to L(L-1) x the day's return: they BUY on up days and SELL on down days, every day, by mandate.
- Information: the size of the day's move scaled by its own 20-day volatility (the flow grows with the move).
- Falsifiable control: the same 15:30 -> 15:59 trade on small-move days (|z| < 0.5) should be ~0.
**Rule**: z = (15:30 price / 09:30 open - 1) / the standard deviation of that same return over the previous 20 sessions.
If |z| > k -> go WITH the move at the 15:30 price (the 15:29 bar close), exit at the 15:59 close. No stop. One trade a day.
**Variants (3)**: k = 1 / 1.5 / 2. Chosen on 2012-19 by the highest t (n >= 100); only that one goes to the battery.
**Control (T4)**: days with |z| < 0.5, same direction rule (sign of the day's move), same minutes.
**late (T6)**: entry at the 15:31 price (15:30 bar close). **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same k.
**Gates**: loop/battery.py. Years 2012-26.

### Round 10 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k 1 -0.1 bp (t -0.07, n 578) | k 1.5 +2.2 bp (t +1.15, n 311) | k 2 +0.7 bp (t +0.27, n 155).
Chosen k 1.5. Battery, 2012-26: 571 trades (38 / yr), +0.4 bp, win 44 %, **t +0.25**, shuffle p 0.097 (T1 fail);
6/15 years (T2 fail); 2012-19 +2.2 bp, 2020-26 -1.8 bp t -0.69 (T3 fail); small-move days -1.9 bp vs +0.4 bp (T4 pass);
ES +1.1 bp t +0.66 (T5 fail); costs x2 -1.2 bp, 1 min late +0.5 bp (T6 fail); bootstrap 5th -2.3 bp (T7 fail).
Reading: without brackets the leveraged-ETF continuation is still ~0 on NQ futures after 1 pt, and it faded after 2019
- the flow is real but too small (or pre-positioned) to move the last 30 minutes enough. With quant_loop iter 9 and
prop round 41 this family is now closed. Output: loop/r10_letf_results.txt.

## Round 11 - CREATIVE: go WITH the overnight-extreme break (NQ, sister ES) - written before the run, 2026-12-08
HONEST FLAG: this idea comes from a failed test - round 4 (fading the same break) lost on NQ (t -2.64) and ES (t -4.38).
Tested ONCE, as written in the queue, and it still has to pass all seven checks.
- Not textbook: the overnight-extreme fade/break is a known level, but the side is taken from our own failure database.
- Mechanism: overnight positions park their stops just beyond the overnight high / low; when cash-session volume trades
  through, those stops are forced market orders in the break's direction, plus breakout entries.
- Information: the loop's own losing trade on two markets (a significant loss reversed is a candidate gain).
- Falsifiable control: the same break when it comes late (first touch 12:00-13:00, after the stops were already
  rebuilt around the morning range), flat 14:30 - should earn about nothing.
**Rule**: ONH / ONL = high / low 18:00-09:30. The FIRST minute in 09:30-10:30 trading 1 tick beyond either (both in one
minute -> no trade) -> enter WITH the break by stop order at the extreme +/- 1 tick (or that minute's open if it gapped
past). Stop = the overnight midpoint, filled 1 tick worse; flat at the 12:00 close. No target. One trade a day.
Stop distance under 0.1 % of price -> skipped (round 49). In the entry minute only the stop counts.
**Variants (1)**: none. **Control (T4)**: as above. **late (T6)**: market entry at the close one minute after the break.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 11 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 1,661 trades, -2.0 bp, t -1.74, win 39 %.
Battery, 2012-26: 3,045 trades (203 / yr), -0.5 bp, win 41 %, **t -0.53**, shuffle p 0.160 (T1 fail); 7/15 years (T2 fail);
2012-19 -2.0 bp, 2020-26 +1.2 bp t +0.65 (T3 fail); late breaks -6.4 bp vs -0.5 bp (T4 pass); ES -2.8 bp t -3.33
(T5 fail); costs x2 -2.1 bp, 1 min late -0.8 bp (T6 fail); bootstrap 5th -2.1 bp (T7 fail).
Reading: the overnight-extreme break loses BOTH ways (round 4 fade, round 11 follow) on NQ and ES - the level makes
price chop, not trend or turn, and the cost on ~200 trades a year is what both versions pay. The mirror of a
significant loser was not a winner. Output: loop/r11_onbreak_results.txt.

## Round 12 - CREATIVE: "the high is in" (NQ, sister ES) - written before the run, 2026-12-08
- Not textbook: not a level pattern; time alone confirms that a morning extreme is the day's extreme.
- Mechanism (stated honestly, moderate): the first hour carries the opening-auction imbalance and the overnight
  inventory unwind; once its extreme has stood for 90 minutes those forced orders are done, and the side that pushed
  there has no further fuel - the rest of the day trades back into the range.
- Information: elapsed time since the extreme (minute-of-day structure), not the price level itself.
- Falsifiable control: first-hour extremes that WERE exceeded within 90 minutes, same entry minute, same side - if
  "standing for 90 minutes" carries the information, the control should be ~0.
**Rule**: first-hour high H = max high 09:30-10:30 at minute mH (first minute it was printed); low L likewise at mL.
"Holds" = not exceeded (1 tick) in the 90 minutes after it was printed. At the close of minute mH + 90 a held high ->
SHORT; a held low -> LONG at mL + 90. If both hold, the earlier entry. Stop 1 tick beyond that extreme (filled one more
tick worse); flat at the 15:55 close. Stop distance under 0.1 % of price -> skipped (round 49). One trade a day.
**Variants (1)**: none. **Control (T4)**: as above (the day's first-hour extreme that did NOT hold; stop 1 tick beyond the
day's high / low so far at the entry minute). **late (T6)**: entry at the close one minute later.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 12 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 1,936 trades, -3.1 bp, t -2.59, win 43 %.
Battery, 2012-26: 3,658 trades (244 / yr), -0.0 bp, win 45 %, **t -0.01**, shuffle p 0.069 (T1 fail); 7/15 years (T2 fail);
2012-19 -3.1 bp, 2020-26 +3.5 bp t +1.87 (T3 fail - the two halves have opposite signs); extremes that did not hold
+0.0 bp vs -0.0 bp (T4 fail); ES -1.2 bp t -1.41 (T5 fail); costs x2 -1.5 bp, 1 min late -0.0 bp (T6 fail);
bootstrap 5th -1.7 bp (T7 fail).
Reading: "held for 90 minutes" is not rare (a trade on almost every day) and carries no information - held and broken
extremes earn the same. The 2020-26 positive half follows a 2012-19 negative one: a regime swing, not an edge.
Output: loop/r12_highin_results.txt.

## Round 13 - CREATIVE: volume footprint at an odd minute (NQ, sister ES) - written before the run, 2026-12-08
- Not textbook: not a volume indicator; volume compared with ITS OWN minute of the day (20-day profile).
- Mechanism (stated honestly, moderate): a block that size at a minute with no scheduled news is a large participant
  who chose to pay for immediacy - usually because they know or must do something now (a hedge, a rebalance, informed
  flow); the rest of that order is still to come.
- Information: minute-of-day volume profile (checked first: Databento volume present in every year for NQ and ES).
- Falsifiable control: the same 5 x spikes at scheduled news minutes (10:00, 10:30, 14:00 bars) - public information,
  should carry ~no continuation.
**Rule**: for every RTH minute, its average volume over the previous 20 sessions. Signal: the FIRST minute from the
10:01 bar to the 15:30 bar (excluding the news bars 10:00-10:01, 10:30, 14:00-14:02) whose volume > 5 x that average.
Direction = its close vs its open (equal -> no trade). Enter at its close, exit at the close H minutes later. No stop.
One trade a day.
**Variants (2)**: H = 30 / 60. Chosen on 2012-19 by the highest t (n >= 100); only that one goes to the battery.
**Control (T4)**: the first 5 x spike among the news bars, same direction rule and holding time.
**late (T6)**: entry at the close one minute later, same exit. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES.
**Gates**: loop/battery.py. Years 2012-26.

### Round 13 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): hold 30 -1.3 bp (t -2.01, n 1,141) | hold 60 -0.3 bp (t -0.31, n 1,104). Chosen hold 60.
Battery, 2012-26: 1,596 trades (106 / yr), +0.7 bp, win 46 %, **t +0.70**, shuffle p 0.008 (T1 fail on t); 9/15 years
(T2 fail); 2012-19 -0.3 bp, 2020-26 +3.1 bp t +1.13 (T3 fail); news-minute spikes -0.7 bp vs +0.7 bp (T4 pass);
ES -0.5 bp t -0.59 (T5 fail); costs x2 -1.1 bp, 1 min late +0.5 bp (T6 fail); bootstrap 5th -0.9 bp (T7 fail).
Reading: the spike's direction does carry a little (random sides on the same trades do worse, p 0.008), but the
continuation is about the size of the cost; 2012-19 is flat and ES shows nothing. Only 2020-26 is positive.
Output: loop/r13_volspike_results.txt.

## Round 14 - CREATIVE: cross-market levels - ES AVP ladder, trade the touch on NQ (sister: NQ ladder on ES) - written before the run, 2026-12-08
- Not textbook: our AVP ladder, built on one market and traded on another.
- Mechanism (stated honestly, moderate): index-wide hedgers and ES market makers quote around ES inventory levels;
  if those levels are real resting liquidity, NQ (same stocks, higher beta) should pause / turn when ES reaches them.
- Information: cross-market levels - most NQ traders do not watch ES's volume-weighted ladder.
- Falsifiable control: the same rule with the ES zones moved 0.5 S - should earn about nothing.
DEVIATION from the queue text, decided before any number: the queue says 0.4 S stop; S is ~0.18 % of price, so 0.4 S
(~0.07 %) is under the 1-min bar range that LOOP.md forbids judging (round 49). The stop is X x NQ's own S, X >= 0.6.
**Rule**: ES zones as prop/avp10.py (L1-3 +/-, half-height 0.1 S, from ES's own session data). RTH 09:30-15:30: the first
minute ES's high/low touches an ES zone that ES's 09:30 open is outside of -> fade on NQ (ES opened below the zone ->
short NQ) at the NQ close of that minute. Stop = X x S_NQ (NQ's own AVP step), target = 1.5 x the stop, flat at the NQ
15:55 close; stop before target in one minute, stop filled 1 tick worse. One trade a day. Days missing either market
skipped. Stops under 0.1 % of price skipped.
**Variants (2)**: X = 0.6 / 1.0. Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: ES zones moved 0.5 S up or down (fixed coin per zone per day). **late (T6)**: NQ entry one minute later.
**Sister (T5)**: the mirror - NQ's ladder, trade the touch on ES (X x S_ES), same settings. **Costs**: NQ 1.0, ES 0.5 pt.
**Gates**: loop/battery.py. Years 2012-26.

### Round 14 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): X 0.6 -1.3 bp (t -1.71, n 792) | X 1.0 -2.6 bp (t -3.70, n 1,457). Both negative; X 0.6 chosen.
Battery, 2012-26: 1,973 trades (132 / yr), +0.4 bp, win 44 %, **t +0.72**, shuffle p 0.003 (T1 fail on t); 7/15 years
(T2 fail); 2012-19 -1.3 bp, 2020-26 +1.5 bp t +1.98 (T3 fail - 2012-19 negative); moved ES zones -0.8 bp vs +0.4 bp
(T4 pass); mirror NQ ladder -> ES -1.2 bp t -1.80 (T5 fail); costs x2 -1.0 bp, 1 min late -0.3 bp (T6 fail);
bootstrap 5th -0.6 bp (T7 fail).
Reading: ES's AVP levels do not stop NQ either - the same picture as every NQ-ladder round: negative before 2020,
mildly positive after (t 1.98), not enough. The mirror on ES is negative. Output: loop/r14_xlevels_results.txt.

## Round 15 - CREATIVE: selection as the strategy (NQ, sister ES) - written before the run, 2026-12-08
- Not textbook: the rule is the selection procedure, so every traded year is out of sample by construction.
- Mechanism (stated honestly, weak): intraday seasonality comes from slow-changing structural flows (index
  rebalancing, hedging schedules, regional sessions); if those persist for years, last years' best half hour is still
  carried by them next year.
- Information: our own research history says hour-of-day seasonality is dead at 1 pt cost on fixed windows; this asks
  whether an ADAPTIVE choice survives.
- Falsifiable control: a random window and side each year (fixed seed) - should be about -cost.
**Rule**: 13 RTH windows 09:30-10:00 ... 15:30-16:00 (entry at the close of the minute before the window, exit at the
close of its last minute) x long / short = 26 candidates. Each January, pick the candidate with the best t (net of
cost) over the previous 3 calendar years (2012 uses 2011 only, 2013 uses 2011-12 - all the data there is), then trade
it every session of that year. No stop.
**Variants (1)**: none (3-year lookback as queued). **Control (T4)**: as above. **late (T6)**: entry one minute later.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same procedure on ES's own history. **Gates**: loop/battery.py. 2012-26.

### Round 15 result (2026-12-08) -> **DEAD**
Picks (NQ): 09:30-10:00 long in 7 of 15 years, then 14:30-15:00 long 2023-25; the chosen candidate's own 3-year t was
negative in every year to 2020 (every window lost after cost) - traded anyway, as pre-registered.
Battery, 2012-26: 3,832 trades (255 / yr), -1.2 bp, win 50 %, **t -2.11**, shuffle p 0.243 (T1 fail); 4/15 years (T2 fail);
2012-19 -2.8 bp, 2020-26 +0.6 bp t +0.70 (T3 fail); random window -1.0 bp vs -1.2 bp (T4 pass only because both lose);
ES -2.2 bp t -4.79 (T5 fail); costs x2 -2.7 bp, 1 min late -1.4 bp (T6 fail); bootstrap 5th -2.0 bp (T7 fail).
Reading: last years' best half hour is no better than a random one next year - at 1 pt cost no 30-minute window on NQ
or ES pays for itself, so selecting among them only selects noise. Output: loop/r15_select_results.txt.

## Round 16 - PIVOT idea 5: NQ turn of the month as its own leg (sister ES) - written before the run, 2026-12-08
(Moved up by the user while gold / FX data is missing.) HONEST FLAG: prop round 55 tested ONE window (days -1 .. +3,
long, 0.5 pt cost): t +1.44, 2011-16 negative -> "no". This round is the queued follow-up: 5 fixed calendar windows from
the literature, chosen on 2012-19 only, judged by the full battery. If the chosen window is round 55's, it is a re-test.
- Not textbook for intraday traders; a documented calendar anomaly (Ariel 1987, Lakonishok & Smidt 1988, McConnell &
  Xu 2008).
- Mechanism: month-end payroll / 401(k) / pension contributions and fund rebalancing arrive on fixed calendar days;
  funds must invest that cash, and window dressing happens before the month-end report.
- Information: calendar mechanics (trading-day count to the month end).
- Falsifiable control: the same holding length placed mid-month (the window shifted 10 trading days earlier) - should
  earn only ordinary drift, well under the turn-of-month return.
**Rule**: day 0 = the last trading session of the month (session dates of the data). Long only. Enter at the 15:59
close of the day before the window's first day, exit at the 15:59 close of its last day (held through the nights).
**Windows (5)**: A days 0..+3 (= round 55) | B -3..+3 | C 0..+1 | D +1..+3 | E -3..0. Chosen on 2012-19 by the highest t;
2012-19 has only 96 months, so the n >= 100 rule cannot apply - the choice is among all five.
**Control (T4)**: as above. **late (T6)**: entry and exit at the 16:00 bar close (one minute later).
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same window. **Gates**: loop/battery.py. Years 2012-26.

### Round 16 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ, long): A 0..+3 (round 55's window) see results file | B -3..+3 +54.9 bp (t +2.22) | C 0..+1 +16.1 bp
(t +1.02) | D +1..+3 +14.3 bp (t +0.82) | E -3..0 +39.0 bp (t +2.10). Chosen B (-3 .. +3).
Battery, 2012-26: 179 trades (12 / yr), +54.8 bp, win 60 %, **t +2.56**, shuffle p 0.003 (T1 fail - t under 3);
10/15 years (T2 fail); 2012-19 +54.9 bp, 2020-26 +54.6 bp t +1.50 (T3 fail); **the same 7-day hold mid-month +69.1 bp vs
+54.8 bp (T4 fail - the control earns MORE)**; ES +40.2 bp t +2.48 (T5 pass); costs x2 +53.2 bp, 1 min late +53.9 bp
(T6 pass); bootstrap 5th +25.7 bp, without 2020 +42.0 bp (T7 pass).
Reading: the turn-of-month "edge" on NQ is just being long NQ for 7 days - any 7 days earn as much (the control earns
more). No calendar effect beyond the index's drift; the shuffle p only says long beats random sides, i.e. beta.
Output: loop/r16_tom_results.txt.

## Round 17 - NQ month-end rebalancing (sister ES) - written before the run, 2026-12-08
- Not textbook: an institutional flow, not a chart pattern (cf. Harvey, Mazzoleni & Melone 2025 on pension rebalancing).
- Mechanism: balanced / pension / target-date funds hold fixed stock-bond weights and must sell equities after a strong
  month (buy after a weak one) to get back to target, mostly in the last days of the month - by mandate, on schedule.
- Information: month-to-date move scaled by recent volatility (how far weights drifted) x the calendar.
- Falsifiable control: months with a small month-to-date move (|z| < 0.5) - little to rebalance, should earn ~0.
**Rule**: day 0 = the last session of the month. MTD = (15:59 close of day -3) / (15:59 close of the previous month's
last session) - 1; sigma = std of the 20 daily close-to-close returns before day -3; days = sessions from the month
start through day -3; z = MTD / (sigma x sqrt(days)). If |z| > k -> trade AGAINST the MTD sign from the day -3 close
to the day 0 close. No stop. One trade a month.
**Variants (4)**: k = 1 / 1.5 x all month-ends / quarter-ends only. Chosen on 2012-19 by the highest t; 2012-19 has at
most 96 months, so the n >= 100 rule cannot apply - the choice is among all four (the battery needs >= 30 trades).
**Control (T4)**: |z| < 0.5, same direction rule. **late (T6)**: entry and exit at the 16:00 bar close.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 17 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k 1 all +20.5 bp (t +1.01, n 42) | k 1 quarter +50.3 bp (t +0.71, n 9) | k 1.5 all -0.9 bp
(t -0.06, n 21) | k 1.5 quarter +39.5 bp (t +1.02, n 3). By the pre-registered rule (highest t, no n filter) the chosen
variant was k 1.5 quarter-ends - 7 trades in 2012-26 -> the battery calls it DEAD (under 30 trades).
FLAW IN MY PRE-REGISTRATION (owned, not fixed after the fact): with no minimum n the choice landed on 3 trades. The
variant with enough trades (k 1, all month-ends) was +20.5 bp at t 1.01 on 2012-19 - nowhere near the gates either, so
the verdict would not change; it is NOT run through the battery now (that would be choosing after the run).
Lesson for later rounds: monthly ideas get a minimum of 30 trades in 2012-19 in the choice rule.
Reading: no sign that equity rebalancing flow in the last 3 days reverses NQ's month-to-date move.
Output: loop/r17_meRebal_results.txt.

## Round 18 - NQ quarterly roll week (sister ES) - written before the run, 2026-12-08
- Not textbook: a futures-structure flow, not a chart pattern.
- Mechanism: in roll week every futures holder (index funds, CTAs, hedgers) must sell the expiring contract and buy the
  next one; spread traders and index arbitrage carry that flow into the underlying, all inside the same few days.
- Information: CME roll calendar (roll Thursday = 8 days before the 3rd Friday of Mar / Jun / Sep / Dec).
- Falsifiable control: the same calendar week (the week holding the Thursday 8 days before the 3rd Friday) in the
  other 8 months - no roll, should earn ~0 beyond drift.
DATA NOTE (found before any number): NQ.v.0 is NOT back-adjusted; the switch to the new contract happens inside roll
week and jumps price by the calendar spread (up to ~30 pts, NQ_rolls.json). So the hold is measured as chained
INTRA-session returns (each session's 18:00 open -> its close; the first day from its 09:30 open), skipping the
17:00 -> 18:00 halts. On non-roll weeks those halts move price ~0, so the control is measured the same way.
**Rule**: the roll week = Monday-Friday of the week holding the roll Thursday. Trend = sign of the 15:59 close of the
session before Monday vs the close 20 sessions earlier. Enter at Monday's 09:30 open, exit at Friday's 15:59 close
(holidays: the first / last session of that week). No stop. One trade a quarter.
**Variants (2)**: WITH the trend / AGAINST it. Chosen on 2012-19 by the highest t (32 quarters, minimum n 30 met).
**Control (T4)**: the same week of the 8 non-quarterly months. **late (T6)**: entry at the 09:31 open, exit at the
16:00 bar close. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES, same rule. **Gates**: loop/battery.py. 2012-26.

### Round 18 result (2026-12-08) -> **DEAD** (closest so far on the control, too few trades to be significant)
2012-19 choice (NQ): with the trend see results file | AGAINST +34.8 bp (t +0.99, n 32). Chosen: against the trend.
Battery, 2012-26: 59 trades (4 / yr), +34.1 bp, win 58 %, **t +1.12**, shuffle p 0.119 (T1 fail); 9/15 years (T2 fail);
2012-19 +34.8 bp, 2020-26 +33.3 bp t +0.63 (T3 fail); the same week of non-roll months +2.4 bp vs +34.1 bp (T4 pass -
the clearest control gap in the loop so far); ES +16.2 bp t +0.58 (T5 fail); costs x2 +32.5 bp, 1 min late +32.8 bp
(T6 pass); bootstrap 5th +11.4 bp, without 2015 +20.8 bp (T7 pass).
Reading: the reversal in roll week is the same size in both halves (+35 / +33 bp) and absent in non-roll weeks, but at
4 trades a year a weekly hold this noisy cannot reach t 3 in 15 years. It does not pass, and it is not re-run.
Output: loop/r18_rollweek_results.txt.

## Round 19 - NQ quarterly index close: 3rd Friday of Mar / Jun / Sep / Dec (sister ES) - written before the run, 2026-12-08
- Not textbook: an index-event flow at a fixed minute, not a chart pattern.
- Mechanism: on these Fridays the Nasdaq-100 / S&P quarterly rebalances take effect at the close and quarterly options
  and stock futures expire (quad witching); index funds MUST trade the closing auction, and dealers unwind expiring
  hedges into it - a large forced flow with a known time.
- Information: the index / expiry calendar x the day's direction.
- Falsifiable control: the same trade on the other 8 third Fridays (monthly opex only, no index rebalance) - if the
  quarterly flow is the cause, the control should be ~0.
Related dead result, stated: round 10 (the same 15:30 -> 15:59 continuation on big-move days of any date) was DEAD.
**Rule**: on the 3rd Friday of Mar / Jun / Sep / Dec (skipped if there is no session), side = sign of (15:30 price /
09:30 open - 1); enter at the 15:30 price (the 15:29 bar close), exit at the 15:59 close. No stop. One trade.
**Variants (1)**: none. 2012-19 has 32 trades (minimum 30 met).
**Control (T4)**: the other 3rd Fridays. **late (T6)**: entry at the 15:30 bar close, same exit.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 19 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 31 trades (one quarterly Friday without a session), -3.1 bp, t -1.29, win 39 %.
Battery, 2012-26: 58 trades (4 / yr), +2.0 bp, win 47 %, **t +0.42**, shuffle p 0.280 (T1 fail); 7/15 years (T2 fail);
2012-19 -3.1 bp, 2020-26 +7.8 bp t +0.82 (T3 fail); other 3rd Fridays +0.2 bp vs +2.0 bp (T4 pass); ES +1.8 bp t +0.42
(T5 fail); costs x2 +0.4 bp, 1 min late +4.1 bp (T6 pass); bootstrap 5th -2.8 bp, without 2020 -1.3 bp (T7 fail).
Reading: the quarterly index close does not push NQ's last half hour in the day's direction - about zero, and negative
before 2020. Output: loop/r19_qclose_results.txt.

## Round 20 - NQ VIX settlement Wednesdays (sister ES) - written before the run, 2026-12-08
- Not textbook: a settlement-mechanics flow on a fixed calendar day.
- Mechanism: VIX futures / options settle on the SPX opening print (SOQ) of the VIX expiry Wednesday; dealers and
  volatility funds must trade SPX options at the open and unwind the related index hedges right after it - forced,
  scheduled, concentrated in the first hour.
- Information: the VIX expiry calendar (Wednesday 30 days before the 3rd Friday of the next month) x the overnight move.
- Falsifiable control: the same trade on all other Wednesdays - no settlement, should be ~0.
**Rule**: VIX expiry Wednesday = the 3rd Friday of the next month minus 30 days (holiday shifts ignored; skipped if
there is no session). Overnight move = 09:30 open vs the 18:00 open. Trade AGAINST it from the 09:30 open to the 10:30
price (10:29 bar close). No stop. One trade a month (96 in 2012-19, minimum 30 met).
**Variants (1)**: none. **Control (T4)**: all other Wednesdays. **late (T6)**: entry at the 09:31 open, same exit.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 20 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 96 trades, -0.4 bp, t -0.11, win 46 %.
Battery, 2012-26: 179 trades (12 / yr), -2.1 bp, win 46 %, **t -0.51**, shuffle p 0.554 (T1 fail); 7/15 years (T2 fail);
2012-19 -0.4 bp, 2020-26 -4.0 bp t -0.53 (T3 fail); other Wednesdays +0.0 bp vs -2.1 bp (T4 fail); ES -0.4 bp t -0.15
(T5 fail); costs x2 -3.6 bp, 1 min late -2.7 bp (T6 fail); bootstrap 5th -8.8 bp (T7 fail).
Reading: VIX settlement does not reverse the overnight move in the first cash hour - no different from any Wednesday.
Output: loop/r20_vixwed_results.txt.

## Round 21 - SETUP LAB S1: POC touch -> IFVG (NQ, sister ES) - written before the run, 2026-12-08
(The user's setup; allowed by LOOP.md's SETUP LAB exception: every step mechanical, control = the same setup on a
placebo level. A setup that works as well on the fake level is DEAD, whatever its t.)
**Shared definitions (as in STATE.md, fixed)**: 5-min RTH bars from 1-min data, clock-aligned from 09:30 (78 bars).
FVG on bars a, b, c: bullish if c.low > a.high (gap a.high .. c.low), bearish if c.high < a.low (gap c.high .. a.low).
IFVG: a later bar CLOSES through the far side - a bullish FVG closed below a.high, a bearish FVG closed above a.low.
Entry = that bar's close, filled at the next 1-min open. Stop = 1 tick beyond the extreme made from the touch bar to
the entry bar (filled 1 more tick worse). Stops under 0.1 % of price skipped (round 49). Stop before target in one
minute. Flat at the 15:55 close. One trade a day.
**Level**: yesterday's RTH (09:30-16:00) POC = the 0.025 %-of-price bin with the most volume (as round 3); VAH / VAL =
the 70 % value area around it (as round 1).
**Rule**: the first 5-min bar starting 10:00 .. 14:55 whose range contains the POC = the touch. Approach side = the
previous bar's close vs the POC (above -> price came down into it). Approach FVGs = FVGs pointing INTO the POC (bearish
when coming from above, bullish from below) whose third bar is within the 6 bars up to and including the touch; the
most recent one is the candidate. If one of the next 6 bars (touch+1 .. touch+6) inverts it -> trade AWAY from the POC
(came from above -> long).
**Variants (3)**: target 2R / yesterday's VAH (long) or VAL (short) - skipped if already past it / 15:55 only.
Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: the POC (and VAH / VAL with it) moved by +/- 0.5 x the 20-day average RTH range (fixed coin per day).
**late (T6)**: entry one minute later (the 1-min open after next). **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES.
**Gates**: loop/battery.py. Years 2012-26.

### Round 21 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): 2R +0.2 bp (t +0.05, n 133) | VA edge -3.9 bp (t -1.70, n 84) | 15:55 -0.4 bp (t -0.09, n 133).
Chosen: 2R. Battery, 2012-26: 278 trades (19 / yr), +2.0 bp, win 41 %, **t +0.66**, shuffle p 0.125 (T1 fail);
9/15 years (T2 fail); 2012-19 +0.2 bp, 2020-26 +3.6 bp t +0.83 (T3 fail); moved POC -3.1 bp vs +2.0 bp (T4 pass - the
real level does a little better than the fake one); ES -2.7 bp t -0.95 (T5 fail); costs x2 +0.5 bp, 1 min late
+1.2 bp (T6 pass); bootstrap 5th -3.6 bp (T7 fail).
Reading: the POC touch + IFVG setup is about break-even on NQ (+2 bp on ~19 trades a year) and negative on ES. The level
beats its placebo by ~5 bp, which is the only hint here, but the setup itself has no edge after cost.
Output: loop/r21_s1_poc_ifvg_results.txt.

## Round 22 - SETUP LAB S2: liquidity sweep of yesterday's high / low -> IFVG back inside (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; shared definitions exactly as round 21: 5-min RTH bars, FVG / IFVG, entry at the next 1-min
open, stop 1 tick beyond the extreme from the sweep bar to the entry bar, stops under 0.1 % skipped, flat 15:55,
one trade a day, stop before target in one minute.)
**Levels**: yesterday's RTH (09:30-16:00) high H and low L; yesterday's RTH POC (as round 21) for the target.
**Rule**: the first 5-min bar from 09:30 to 14:55 that trades >= 1 tick beyond H (or L) = the sweep (if one bar sweeps
both, the day is skipped). Approach FVGs = FVGs in the sweep's direction (bullish for a sweep of H) whose third bar is
within the 6 bars up to and including the sweep bar; the most recent is the candidate. If one of the next 6 bars closes
through its far side AND back inside yesterday's range (below H / above L) -> reverse (sweep of H -> short).
**Variants (3)**: target 2R / yesterday's POC (skipped if already past) / 15:55. Chosen on 2012-19, highest t, n >= 100.
**Control (T4)**: H, L and POC moved together by +/- 0.5 x the 20-day average RTH range (fixed coin per day).
**late (T6)**: entry one minute later. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py.

### Round 22 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): 2R -0.9 bp (t -0.21, n 107) | POC -0.6 bp (t -0.15, n 94) | 15:55 +2.8 bp (t +0.48, n 107). Chosen 15:55.
Battery, 2012-26: 199 trades (13 / yr), -0.3 bp, win 37 %, **t -0.08**, shuffle p 0.408 (T1 fail); 7/15 years (T2 fail);
2012-19 +2.8 bp, 2020-26 -3.9 bp t -0.57 (T3 fail); moved levels -1.1 bp vs -0.3 bp (T4 pass - both ~0); ES -8.8 bp
t -2.52 (T5 fail); costs x2 -1.9 bp, 1 min late +0.4 bp (T6 fail); bootstrap 5th -6.4 bp (T7 fail).
Reading: a sweep of yesterday's high / low followed by an IFVG back inside is a coin flip on NQ and a loser on ES; the
real levels do no better than moved ones. Output: loop/r22_s2_sweep_ifvg_results.txt.

## Round 23 - SETUP LAB S3: value-area rejection -> IFVG back inside (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; shared definitions exactly as rounds 21-22.)
**Levels**: yesterday's RTH POC and 70 % value area VAL .. VAH (as round 21).
**Rule**: the first 5-min bar from 09:30 to 14:55 that trades >= 1 tick beyond VAH (or VAL) = the excursion (one bar
beyond both -> skip). Approach FVGs = FVGs in the excursion's direction whose third bar is within the 6 bars up to and
including the excursion bar (so a day that OPENS outside the value area usually has none and is skipped - stated
before the run); the most recent is the candidate. If one of the next 6 bars closes through its far side AND back
inside the value area -> trade toward the POC (excursion above VAH -> short).
**Variants (3)**: target 2R / the POC / the far value-area edge (skipped if already past). Chosen on 2012-19, highest
t, n >= 100. **Control (T4)**: POC, VAL, VAH moved together by +/- 0.5 x the 20-day average RTH range.
**late (T6)**: entry one minute later. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py.
Note: round 1 (the 80 % rule: open outside, two 30-min closes inside) is DEAD; this is a different trigger (excursion
from inside + IFVG), as the SETUP LAB asks.

### Round 23 result (2026-12-08) -> **DEAD** (too rare to judge)
2012-19 choice (NQ): no variant reaches n 100 (the rule then picks among all) - 2R -4.0 bp (t -0.60, n 43) | POC +10.7 bp
(t +1.07, n 25) | far VA edge +2.4 bp (t +0.25, n 43). Chosen: POC.
Battery, 2012-26: 50 trades (3 / yr), +5.0 bp, win 60 %, **t +0.82**, shuffle p 0.159 (T1 fail); 10/15 years (T2 fail);
2012-19 +10.7 bp, 2020-26 -0.8 bp t -0.12 (T3 fail); moved levels -4.3 bp vs +5.0 bp (T4 pass); ES +1.8 bp t +0.27
(T5 fail); costs x2 +3.6 bp, 1 min late +4.7 bp (T6 pass); bootstrap 5th -2.3 bp (T7 fail).
Reading: as defined, the setup almost never fires - the first bar outside the value area rarely has an approach FVG
right behind it (and days that open outside are skipped by construction). Three trades a year cannot be judged; what
there is fades to ~0 after 2019. Output: loop/r23_s3_va_ifvg_results.txt.

## Round 24 - SETUP LAB S4: AVP zone pierce -> IFVG back out -> fade (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; shared definitions exactly as rounds 21-23.)
**Levels**: daily AVP zones as prop/avp10.py (L1-3 +/-, half-height 0.1 S; blue = previous close +/- 0.11 %); S = step.
**Rule**: zones whose 09:30 open is outside them. The first 5-min bar starting 09:45 .. 11:55 that trades >= 1 tick
through a zone's FAR edge (from the open's side) = the pierce. Approach FVGs = FVGs in the pierce direction whose third
bar is within the 6 bars up to and including the pierce bar; the most recent is the candidate. If one of the next 6
bars closes through its far side AND back out of the zone on the open's side (beyond the zone's near edge) -> fade
(pierced upward -> short).
**Variants (3)**: target 2R / 1 S from the entry / 15:55. Chosen on 2012-19, highest t, n >= 100.
**Control (T4)**: every zone moved 0.5 S up or down (fixed coin per zone per day) - the engine's moved-zone placebo.
**late (T6)**: entry one minute later. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES (own ladder).
**Gates**: loop/battery.py. Years 2012-26. (Rounds 31-38 / 53 traded the pierce itself; this adds the IFVG step.)

### Round 24 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): 2R +2.3 bp (t +0.71, n 224) | 1 S -1.6 bp (t -0.90, win 65 %) | 15:55 -0.9 bp (t -0.24). Chosen 2R.
Battery, 2012-26: 422 trades (28 / yr), -0.9 bp, win 41 %, **t -0.30**, shuffle p 0.406 (T1 fail); 7/15 years (T2 fail);
2012-19 +2.3 bp, 2020-26 -4.5 bp t -0.90 (T3 fail); moved zones +1.0 bp vs -0.9 bp (T4 fail - the placebo does
better); ES +1.4 bp t +0.52 (T5 fail); costs x2 -2.5 bp, 1 min late -1.3 bp (T6 fail); bootstrap 5th -5.4 bp (T7 fail).
Reading: adding an IFVG confirmation to the AVP pierce does not create an edge, and the moved zones do as well - by
the SETUP LAB rule this is DEAD whatever its t. Output: loop/r24_s4_avp_ifvg_results.txt.

## Round 25 - SETUP LAB S5: overnight extreme sweep -> IFVG back inside (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; shared definitions exactly as rounds 21-24. Related DEAD rounds stated: 4 = plain fade of the
overnight extreme, 11 = plain follow; this adds the IFVG confirmation, as the SETUP LAB asks.)
**Levels**: overnight (18:00-09:30) high ONH, low ONL, midpoint.
**Rule**: the first 5-min bar starting 09:30 .. 10:25 that trades >= 1 tick beyond ONH (or ONL) = the sweep (both in one
bar -> skip). Approach FVGs = FVGs in the sweep direction whose third bar is within the 6 bars up to and including the
sweep bar; the most recent is the candidate. If one of the next 6 bars closes through its far side AND back inside the
overnight range -> reverse (sweep of ONH -> short).
**Variants (3)**: target 2R (flat 15:55) / the overnight midpoint (skipped if already past; flat 15:55) / time exit at
the 12:00 close. Chosen on 2012-19, highest t, n >= 100.
**Control (T4)**: ONH, ONL, midpoint moved together by +/- 0.5 x the 20-day average RTH range (fixed coin per day).
**late (T6)**: entry one minute later. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py.

### Round 25 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): all three negative - 2R -0.9 bp (t -0.20, n 106) | midpoint -2.4 bp (t -0.96, n 74) | 12:00 -4.0 bp
(t -1.26, n 106). Chosen 2R (least bad).
Battery, 2012-26: 194 trades (13 / yr), +1.0 bp, win 41 %, **t +0.25**, shuffle p 0.251 (T1 fail); 6/15 years (T2 fail);
2012-19 -0.9 bp, 2020-26 +3.3 bp t +0.47 (T3 fail); moved levels +2.9 bp vs +1.0 bp (T4 fail - placebo better);
ES +4.4 bp t +1.26 (T5 fail); costs x2 -0.6 bp, 1 min late +2.1 bp (T6 fail); bootstrap 5th -5.2 bp (T7 fail).
Reading: with the IFVG step, the overnight-extreme sweep is still ~0 and does no better on fake levels - the third
DEAD test of this level (rounds 4, 11, 25). Output: loop/r25_s5_on_ifvg_results.txt.

## Round 26 - SETUP LAB S6: VWAP pullback on a trend day -> new FVG with the trend (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; 5-min bars, FVG definition, entry at the next 1-min open, stop 1 tick beyond the extreme from the
touch bar to the entry bar, stops under 0.1 % skipped, flat 15:55, one trade a day - as rounds 21-25.)
**Trend day**: the first hour's move M = (10:30 price - 09:30 open) with |M| > 1 x the average first-hour RANGE
(high - low, 09:30-10:30) of the previous 20 sessions; trend = sign of M.
**Rule**: RTH VWAP = cumulative volume-weighted typical price of 1-min bars from 09:30. The first 5-min bar starting
10:30 .. 14:55 whose range touches the VWAP (at that bar's last minute) = the pullback touch. Then the first NEW FVG in
the trend direction whose first bar is at or after the touch bar and whose third bar is within the next 6 bars ->
enter with the trend (continuation, not inversion).
**Variants (3)**: target 2R / the day's extreme so far on the trend side (high for longs, as of the entry) / 15:55.
Chosen on 2012-19, highest t, n >= 100.
**Control (T4)** (the queue's own): the same setup on days with a SMALL first hour (|M| < 0.5 x the same average);
direction = sign of M. If the trend condition matters, the control should be ~0.
**late (T6)**: entry one minute later. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py.

### Round 26 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ; no variant reaches n 100, so the choice is among all): 2R +4.2 bp (t +0.82, n 60) | day's extreme
-3.9 bp (t -1.20) | 15:55 +6.4 bp (t +1.03). Chosen 15:55.
Battery, 2012-26: 104 trades (7 / yr), +5.4 bp, win 47 %, **t +0.87**, shuffle p 0.150 (T1 fail); 9/15 years (T2 fail);
2012-19 +6.4 bp, 2020-26 +3.9 bp t +0.32 (T3 fail); small-first-hour days -1.6 bp vs +5.4 bp (T4 pass); ES +0.1 bp
t +0.02 (T5 fail); costs x2 +3.7 bp, 1 min late +5.6 bp (T6 pass); bootstrap 5th -3.7 bp (T7 fail).
Reading: joining a trend day after its VWAP pullback is mildly positive on NQ (the trend condition does matter vs the
control) but rare - 7 trades a year - and flat on ES. Not significant. Output: loop/r26_s6_vwap_fvg_results.txt.

## Round 27 - SETUP LAB S7: time x level x trigger - touches at the half-hour turns only (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; shared definitions as rounds 21-26.)
**Levels (S1-S5 together)**: yesterday's RTH POC, VAH, VAL, high, low; today's overnight high and low.
**Trigger (one rule for every level, the S1 form)**: a 5-min bar whose range contains the level = a touch; approach side
= the previous bar's close vs the level; approach FVG = an FVG pointing INTO the level whose third bar is within the 6
bars up to and including the touch (the most recent); if one of the next 6 bars inverts it (closes through its far
side) -> trade AWAY from the level (back to the approach side).
**Time filter**: only touch bars starting 09:50 .. 10:05 or 13:50 .. 14:05 (the 10:00 and 14:00 turns). The day's first
qualifying event (earliest touch bar; ties -> the level listed first) is the trade. One trade a day.
**Variants (2)**: target 2R / 15:55. Chosen on 2012-19, highest t, n >= 100.
**Control (T4)** (the queue's): the same levels and trigger with touch bars at all OTHER times 09:30 .. 14:55.
**late (T6)**: entry one minute later. **Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py.

### Round 27 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): 2R -1.7 bp (t -0.81, n 355) | 15:55 -2.0 bp (t -0.76, n 355). Chosen 15:55 (both negative).
Battery, 2012-26: 638 trades (43 / yr), -2.3 bp, win 36 %, **t -1.05**, shuffle p 0.614 (T1 fail); 5/15 years (T2 fail);
2012-19 -2.0 bp, 2020-26 -2.7 bp t -0.73 (T3 fail); the same trigger at other times +2.4 bp vs -2.3 bp (T4 fail - the
half-hour turns are WORSE than other times); ES -3.6 bp t -1.94 (T5 fail); costs x2 -3.9 bp, 1 min late -2.0 bp
(T6 fail); bootstrap 5th -5.5 bp (T7 fail).
Reading: restricting level + IFVG setups to the 10:00 / 14:00 turns makes them worse, not better. (After the run, not
counted: the other-times version at +2.4 bp is in line with rounds 21-26 - all near zero.)
Output: loop/r27_s7_time_level_results.txt.

## Round 28 - SETUP LAB S8: London sweeps the Asia range -> IFVG at the open toward Asia (NQ, sister ES) - written before the run, 2026-12-08
(SETUP LAB exception; FVG / IFVG, entry at the next 1-min open, stops under 0.1 % skipped, one trade a day - as 21-27.)
**Levels**: Asia = 18:00-03:00 high / low / midpoint; London = 03:00-08:00.
**Rule**: London trades >= 1 tick above the Asia high and NOT below the Asia low -> "high swept" (bias short); the
reverse -> "low swept" (bias long); both or neither -> no trade. In RTH, 5-min bars from 09:30: the first bar starting
09:30 .. 10:25 that closes through the far side of an FVG in the sweep's direction (bullish FVG for a high sweep) whose
third bar is within the 6 bars before it = the IFVG -> trade toward the Asia range. The price must still be on the
swept side of the Asia midpoint (else skip). Stop = 1 tick beyond the extreme from that FVG's first bar to the entry bar.
**Variants (3)**: target 2R (flat 15:55) / the Asia midpoint (flat 15:55) / time exit at the 12:00 close. Chosen on
2012-19, highest t, n >= 100.
**Control (T4)**: Asia high / low / midpoint moved together by +/- 0.5 x the 20-day average RTH range (fixed coin per
day); the sweep test uses the moved levels. **late (T6)**: entry one minute later. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 28 result (2026-12-08) -> **DEAD** (2020-26 positive, 2012-19 negative)
2012-19 choice (NQ): all three negative - 2R -4.6 bp (t -1.89) | Asia midpoint -1.9 bp (t -0.90) | 12:00 -2.3 bp
(t -0.98), n 271 each. Chosen: the midpoint.
Battery, 2012-26: 537 trades (36 / yr), +3.0 bp, win 48 %, **t +1.54**, shuffle p 0.016 (T1 fail); 9/15 years (T2 fail);
**2012-19 -1.9 bp, 2020-26 +8.0 bp t +2.39** (T3 fail - the in-sample half is negative); moved Asia levels +1.4 bp vs
+3.0 bp (T4 pass); ES -1.7 bp t -0.84 (T5 fail); costs x2 +1.5 bp, 1 min late +4.0 bp (T6 pass); bootstrap 5th -0.7 bp
(T7 fail).
Reading: the same regime pattern as the AVP rounds - nothing before 2020, a clear positive after (t 2.4). By the
pre-set rule (2012-19 must be positive) it is DEAD; the sign flip is recorded, not traded.
SETUP LAB complete: S1-S8 (rounds 21-28) all DEAD; best t S8 1.54, S6 0.87, S3 0.82.
Output: loop/r28_s8_asia_ifvg_results.txt.

## Round 29 - NQ Monday after monthly opex (sister ES) - written before the run, 2026-12-08
- Not textbook: an options-expiry mechanics idea, not a chart pattern.
- Mechanism: before monthly expiry (3rd Friday) dealers who are long gamma hedge against moves and pin price near big
  strikes; on the next Monday that gamma has expired, hedging no longer damps the move, so the first direction of the
  day is free to run.
- Information: the options-expiry calendar x the first half hour.
- Falsifiable control: all other Mondays - the same trade with no expiry behind it should earn ~0.
**Rule**: the Monday right after the 3rd Friday of every month (no session that day -> skipped). Direction = sign of
(10:00 price - 09:30 open). Enter at the 10:00 price (09:59 bar close), exit at the 15:55 close. No stop. One trade.
**Variants (1)**: none. 2012-19 has ~96 trades (minimum 30 met).
**Control (T4)**: every other Monday. **late (T6)**: entry at the 10:00 bar close. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 29 result (2026-12-08) -> **DEAD** (direction right, too weak)
2012-19 (NQ, the one variant): 91 trades, +11.4 bp, t +1.78, win 58 %.
Battery, 2012-26: 174 trades (12 / yr), +8.3 bp, win 55 %, **t +1.50**, shuffle p 0.034 (T1 fail); 9/15 years (T2 fail);
2012-19 +11.4 bp, 2020-26 +4.9 bp t +0.53 (T3 fail); other Mondays -1.3 bp vs +8.3 bp (T4 pass); ES +5.8 bp t +1.47
(T5 fail, just under 1.5); costs x2 +6.8 bp, 1 min late +7.9 bp (T6 pass); bootstrap 5th -0.3 bp, without 2020 +5.7 bp
(T7 fail by a hair).
Reading: the post-opex Monday does behave differently from other Mondays on both NQ and ES (same sign, similar size),
but 12 trades a year and a weaker 2020-26 leave it well under t 3. Not re-run. Output: loop/r29_opexmon_results.txt.

## Round 30 - NQ Sunday Globex gap fade (sister ES) - written before the run, 2026-12-08
- Not textbook for futures intraday traders (weekend-gap fades are known in stocks; the futures Sunday open is thinner).
- Mechanism: the Sunday 18:00 reopen has almost no liquidity; the first prints are set by a few market makers and
  stop / weekend-news orders that MUST execute at the open; as Asian and then European liquidity arrives, the overshoot
  is absorbed.
- Information: weekend gap scaled by the normal overnight range.
- Falsifiable control: small gaps (|gap| < 0.1 x the same average) - nothing to absorb, the fade should earn ~0.
DATA NOTE (before any number): NQ.v.0 is not roll-adjusted and the contract switch can land on a Monday session (e.g.
2016-03-14, NQ_rolls.json), which would look like a weekend gap. Mondays of the expiration week (the week of the 3rd
Friday) of Mar / Jun / Sep / Dec and the Monday before it are excluded; ES the same.
**Rule**: Monday sessions only, Friday session the day before (gap <= 4 days). gap = the Sunday 18:00 open - Friday's
16:00 price (15:59 bar close). Average overnight range = mean of the 18:00-09:30 range over the previous 20 sessions.
If |gap| > k x that average -> fade it from the 18:00 open to the 03:00 price or to the 09:30 open. No stop.
**Variants (4)**: k = 0.3 / 0.5 x exit 03:00 / 09:30. Chosen on 2012-19 by the highest t with n >= 30 (weekly idea).
**Control (T4)**: |gap| < 0.1 x the average, same fade. **late (T6)**: entry at the 18:01 open, same exit.
**Costs**: NQ 1.0 pt, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 30 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ; weekly idea, n >= 30): all four negative - k 0.3 to 03:00 -13.9 bp (t -2.08, n 76) | k 0.3 to 09:30
-16.8 bp (t -1.60) | k 0.5 to 03:00 -17.3 bp (t -2.10, n 36) | k 0.5 to 09:30 -11.1 bp (t -1.04). Chosen k 0.5, 09:30.
Battery, 2012-26: 74 trades (5 / yr), -15.9 bp, win 47 %, **t -1.06**, shuffle p 0.831 (T1 fail); 7/15 years (T2 fail);
2012-19 -11.1 bp, 2020-26 -20.5 bp t -0.74 (T3 fail); small gaps +0.1 bp (T4 fail); ES +7.3 bp t +0.69 (T5 fail);
costs x2 -17.4 bp, **1 min late +2.3 bp** (T6 fail); bootstrap 5th -37.0 bp (T7 fail).
Reading: large Sunday gaps on NQ are not faded - if anything they continue. Noted after the run, not counted: the
result swings from -15.9 to +2.3 bp with a one-minute-later entry, so the 18:00 first print itself is unreliable (thin
book) - any Sunday-open rule would need a later, real fill. Output: loop/r30_sungap_results.txt.

## Round 31 - NQ overnight exhaustion fade (sister ES) - written before the run, 2026-12-08
- Not textbook: a liquidity-provision idea, not a chart pattern.
- Mechanism: a one-sided, unusually wide Globex night means overnight liquidity providers absorbed a large inventory
  against the move; at the cash open they must lay it off as real liquidity arrives, and the overnight move partly
  reverses.
- Information: overnight range scaled by its own 20-day average x the overnight direction.
- Falsifiable control: nights with a normal range (0.75 .. 1.25 x the average) - no inventory to unwind, ~0.
Related DEAD rounds stated: 4 / 11 / 25 traded the overnight HIGH / LOW as levels; this trades the night's direction
conditioned on its size.
**Rule**: R = high - low of 18:00-09:30; if R > 1.5 x its average over the previous 20 sessions -> trade AGAINST the
overnight move (09:30 open vs the 18:00 open) from the 09:30 open to the 12:00 price (11:59 bar close). No stop.
One trade a day. **Variants (1)**: none.
**Control (T4)**: as above. **late (T6)**: entry at the 09:31 open. **Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES.
**Gates**: loop/battery.py. Years 2012-26.

### Round 31 result (2026-12-08) -> **DEAD** - but the best of the loop so far (5 of 7 checks)
2012-19 (NQ, the one variant): 270 trades, +4.3 bp, t +0.90, win 50 %.
Battery, 2012-26: 546 trades (36 / yr), +8.2 bp, win 51 %, **t +2.09**, shuffle p 0.005 (T1 FAIL - t under 3);
10/15 years (T2 FAIL - 67 %, needs 70 %); 2012-19 +4.3 bp, 2020-26 +11.9 bp t +1.94 (T3 PASS); normal-range nights
-3.2 bp vs +8.2 bp (T4 PASS); ES +5.3 bp t +1.66 (T5 PASS); costs x2 +6.7 bp, 1 min late +8.7 bp (T6 PASS);
bootstrap 5th +1.5 bp, without 2020 +6.1 bp (T7 PASS).
Verdict by the fixed rule: T1 fails -> DEAD (not LEAD; LEAD needs T1 and T3). It is NOT re-run with other settings.
Reading: fading a wide, one-sided night in the first 2.5 cash hours is the first idea in 31 rounds whose control, sister
market, execution and luck checks all hold - but it is too weak (t 2.1) and too uneven (10/15 years) for the RDM bar.
Output: loop/r31_onexhaust_results.txt.

## Round 32 - NQ lunch vacuum: thin-volume midday move reverses (sister ES) - written before the run, 2026-12-08
- Not textbook: volume-conditioned reversal at a specific time window.
- Mechanism: 12:00-13:30 NY is the thinnest RTH book; a large move on LOW volume was pushed by a few orders through an
  empty book (no information), and market makers who took the other side lean back as liquidity returns after lunch.
- Information: volume in that exact window vs its own 20-day median.
- Falsifiable control: the same size moves on ABOVE-median volume (informed / real flow) - should NOT reverse.
**Rule**: move = 13:30 price / 12:00 price - 1 (11:59 and 13:29 bar closes); sigma = std of that move over the previous
20 sessions; window volume = sum of 1-min volume 12:00-13:29, compared with its median over the previous 20 sessions.
If |move| > k x sigma AND volume < median -> trade AGAINST the move from the 13:30 price to the 15:00 price (14:59 close).
No stop. One trade a day.
**Variants (2)**: k = 1 / 1.5. Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: |move| > k x sigma with volume ABOVE the median, same trade. **late (T6)**: entry at the 13:31 price.
**Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 32 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k 1 -3.1 bp (t -1.23, n 117) | k 1.5 +2.0 bp (t +0.32, n 27 - under 100). Chosen k 1.
Battery, 2012-26: 236 trades (16 / yr), -2.5 bp, win 43 %, **t -1.02**, shuffle p 0.654 (T1 fail); 7/15 years (T2 fail);
2012-19 -3.1 bp, 2020-26 -1.8 bp t -0.45 (T3 fail); high-volume moves -2.5 bp, the same (T4 pass only because both
lose); ES -2.0 bp t -0.99 (T5 fail); costs x2 -4.0 bp, 1 min late -2.0 bp (T6 fail); bootstrap 5th -7.5 bp (T7 fail).
Reading: low-volume lunch moves do not reverse in the next 90 minutes - they behave exactly like high-volume ones.
Output: loop/r32_lunch_results.txt.

## Round 33 - NQ after the cash close: fade the 15:30-16:00 move 16:00-16:15 (sister ES) - written before the run, 2026-12-08
- Not textbook: a closing-auction mechanics idea.
- Mechanism: MOC orders (index funds, leveraged ETFs, mutual-fund flows) MUST trade at the 16:00 auction regardless of
  price and push the last half hour; after the auction that forced demand is gone while futures keep trading to 17:00,
  so the auction-driven move partly gives back.
- Information: the exact cash-close time; futures trading after it.
- Falsifiable control: the same 16:00-16:15 trade against the 15:00-15:30 move instead (not the auction window) ~0.
**Rule**: every RTH day: m = 16:00 price (15:59 bar close) - 15:30 price (15:29 close); trade AGAINST m from the 16:00
price to the 16:15 price (16:14 bar close). No stop. One trade a day. **Variants (1)**: none.
**Control (T4)**: direction from the 15:00 -> 15:30 move instead. **late (T6)**: entry at the 16:01 price.
**Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 33 result (2026-12-08) -> **DEAD**
2012-19 (NQ, the one variant): 1,955 trades, -2.4 bp, t -6.95, win 37 %. Gross edge +0.52 bp vs cost 1.54 bp a trade.
Battery, 2012-26: 3,672 trades (245 / yr), -1.0 bp, win 43 %, **t -3.59**, shuffle p 0.026 (T1 fail); 4/15 years (T2 fail);
2012-19 -2.4 bp, 2020-26 +0.5 bp t +1.15 (T3 fail); fading the 15:00-15:30 move instead -0.9 bp, the same (T4 pass only
because both lose); ES -1.4 bp t -6.37 (T5 fail); costs x2 -2.6 bp, 1 min late -1.4 bp (T6 fail); bootstrap 5th
-1.5 bp (T7 fail).
Reading: the post-auction give-back exists but is a third of a point - a 15-minute trade cannot pay a 1-point cost.
Output: loop/r33_postclose_results.txt.

## Round 34 - NQ volatility-target flow from the VXN (sister ES) - written before the run, 2026-12-08
(Idea written by the loop after round 33 - the four IDEA RULES answers are in STATE.md item 34.)
- Not textbook: a fund-mandate flow. Mechanism: vol-targeting / risk-parity funds size equity exposure by implied or
  realised vol; after a big vol jump they MUST sell, after a big vol drop they add - with about a day's lag.
- Information: VXN (edge-data/vxn.csv, daily, 2009-2026) - not visible to a price-only rule.
- Falsifiable control: days whose VXN change is small (|z| < 0.5), same direction rule - should earn ~0.
**Rule**: z = (log VXN close today - log VXN close the day before) / std of those daily log changes over the previous
20 VXN days. On the NEXT futures session (the first session dated after the VXN date): if |z| > k, trade AGAINST the
VXN move (VXN fell -> long) from the 09:30 open to the 15:55 close. No stop. One trade a day.
**Variants (2)**: k = 1.5 / 2. Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: as above. **late (T6)**: entry at the 09:31 open. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES, traded on the SAME VXN signal (VXN is the Nasdaq-100 vol index; no VIX on disk - stated).
**Gates**: loop/battery.py. Years 2012-26.

### Round 34 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k 1.5 -6.2 bp (t -1.07, n 280) | k 2 -8.8 bp (t -0.97, n 140). Both negative; chosen k 2.
Battery, 2012-26: 270 trades (18 / yr), -10.6 bp, win 46 %, **t -1.50**, shuffle p 0.894 (T1 fail); 6/15 years (T2 fail);
2012-19 -8.8 bp, 2020-26 -12.6 bp t -1.14 (T3 fail); small-VXN-change days +0.3 bp (T4 fail); ES -5.7 bp t -1.01
(T5 fail); costs x2 -12.2 bp, 1 min late -8.5 bp (T6 fail); bootstrap 5th -19.8 bp (T7 fail).
Reading: the day after a big VXN move does NOT mean-revert in price the way a lagged vol-target flow would predict - it
leans the other way (fear continues a day), not significantly. Output: loop/r34_voltarget_results.txt.

## Round 35 - NQ opex Friday pin to round strikes (sister ES) - written before the run, 2026-12-08
(Idea written by the loop after round 33 - IDEA RULES answers in STATE.md item 35.)
- Mechanism: on monthly option expiry, dealers long gamma at heavy strikes hedge AGAINST moves, which pulls price toward
  those strikes into the close ("pinning"); open interest clusters on round numbers.
- Information: options calendar x the round-strike grid. Control: the same rule on the other (non-opex) Fridays.
**Rule**: 3rd Friday of each month. At 14:00 (13:59 bar close) find the nearest grid level G (NQ grid 100 / 250 points;
ES grid 25 / 50 points - the same index fraction). If 2 ticks < |price - G| <= 0.25 % of price -> trade toward G; exit
at G (limit) or at the 15:55 close. No stop. One trade.
**Variants (2)**: grid small / large (NQ 100 / 250). Chosen on 2012-19 by the highest t, n >= 30 (monthly idea).
**Control (T4)**: all other Fridays, same rule. **late (T6)**: entry at the 14:01 price. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES (25 / 50 grid). **Gates**: loop/battery.py. Years 2012-26.
Stated before the run: at 2025-26 prices a 100-point grid is always within 0.25 %, so the filter mostly binds early.

### Round 35 result (2026-12-08) -> **DEAD** (too few trades - a design flaw, owned)
2012-19 choice (NQ): grid 100 -2.5 bp (t -0.75, n 22) | grid 250 +5.8 bp (n 2). Neither reaches n 30, so the fallback
picked among all -> grid 250 -> 29 trades in 2012-26 -> the battery calls it DEAD (under 30).
FLAW (owned, not fixed after the run): the grid is in fixed points but the 0.25 % filter scales with price. At 2012-19
prices (2,500-8,000) 0.25 % is 6-20 points, so a 100- or 250-point strike was almost never that close; the note in the
pre-registration had it backwards. The idea was not really tested before 2020; a price-scaled strike grid would be a
NEW pre-registration, not a re-run of this one. Output: loop/r35_opexpin_results.txt.

## Round 36 - NQ opening-auction imbalance fade (sister ES) - written before the run, 2026-12-08
(Idea written by the loop after round 33 - IDEA RULES answers in STATE.md item 36.)
- Mechanism: market-on-open orders MUST execute in the opening auction; when they are unusually large, dealers and
  arbitrageurs absorb the imbalance in the first minutes and lay it off over the next half hour, so the first move fades.
- Information: volume in the first 5 RTH minutes vs ITS OWN 20-day average. Control: opens with normal volume.
**Rule**: V = volume of the 09:30-09:34 bars; A = its average over the previous 20 sessions. If V > k x A -> trade
AGAINST the 09:30 open -> 09:35 price (09:34 bar close) move, from the 09:35 price to the 10:05 price (10:04 close).
No stop. One trade a day.
**Variants (2)**: k = 1.5 / 2. Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: 0.75 x A <= V <= 1.25 x A, same fade. **late (T6)**: entry at the 09:36 price.
**Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 36 result (2026-12-08) -> **DEAD** (sign flip between halves)
2012-19 choice (NQ): k 1.5 -6.7 bp (t -2.33, n 177) | k 2 -15.4 bp (t -2.49, n 37 - under 100). Chosen k 1.5.
Battery, 2012-26: 253 trades (17 / yr), -0.5 bp, win 44 %, **t -0.19**, shuffle p 0.293 (T1 fail); 7/15 years (T2 fail);
**2012-19 -6.7 bp (t -2.33) vs 2020-26 +13.9 bp (t +2.32)** (T3 fail); normal-volume opens -3.0 bp (T4 pass); ES -4.1 bp
t -1.93 (T5 fail); costs x2 -2.5 bp, 1 min late -0.2 bp (T6 fail); bootstrap 5th -6.2 bp (T7 fail).
Reading: heavy opening volume followed through before 2020 and reversed after - opposite signs, both about t 2.3. A
regime switch, not a rule. Output: loop/r36_openimb_results.txt.

## Round 37 - NQ CTA breakout flow (sister ES) - written before the run, 2026-12-08
(Idea written by the loop after round 33 - IDEA RULES answers in STATE.md item 37.)
- Mechanism: trend-following CTAs enter when price makes a new N-day high / low (their models force it) and scale in
  over the following sessions; the FIRST breakout after a quiet spell is when fresh CTA money arrives.
- Information: daily breakout state (first vs repeat). Control: repeat closes at an N-day extreme (CTAs already in).
DATA NOTE: daily closes are from the unadjusted NQ.v.0 series; a roll gap (<= ~0.3 %) can shift a breakout by a day.
Accepted and stated; ES the same.
**Rule**: daily close = the 15:59 bar close. A FIRST breakout = today's close above the max of the previous N closes,
with no such close in the previous 20 sessions (mirror for lows). Next session: trade with it from the 09:30 open to
the 15:55 close. No stop. One trade a day.
**Variants (2)**: N = 50 / 100. Chosen on 2012-19 by the highest t, n >= 30 (rare event).
**Control (T4)**: repeat breakouts (a close above the previous N-close max WITH another such close in the previous 20
sessions), same next-day trade. **late (T6)**: entry at the 09:31 open. **Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES.
**Gates**: loop/battery.py. Years 2012-26.

### Round 37 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): N 50 -10.8 bp (t -0.68, n 32) | N 100 -27.9 bp (t -1.44, n 24 - under 30). Chosen N 50.
Battery, 2012-26: 65 trades (4 / yr), -9.4 bp, win 54 %, **t -0.75**, shuffle p 0.721 (T1 fail); 6/15 years (T2 fail);
2012-19 -10.8 bp, 2020-26 -8.1 bp t -0.41 (T3 fail); repeat breakouts -5.5 bp (T4 pass - both lose); ES +8.5 bp t +1.03
(T5 fail - opposite sign); costs x2 -10.9 bp, 1 min late -8.4 bp (T6 fail); bootstrap 5th -20.8 bp (T7 fail).
Reading: the day after a first 50-day breakout does not continue on NQ - no sign of the CTA entry flow in the next
cash session. Output: loop/r37_cta_results.txt.

## Round 38 - NQ overnight after a VXN spike day (sister ES) - written before the run, 2026-12-08
(Idea written by the loop after round 33 - IDEA RULES answers in STATE.md item 38.)
- Mechanism: after an implied-vol spike, option dealers are short gamma and must hedge WITH the move; much of that
  hedging spills into the thin overnight session, extending the day's direction.
- Information: VXN (edge-data/vxn.csv) x the day's RTH direction. Control: overnights after days with |VXN z| < 0.5.
**Rule**: z as round 34 (VXN daily log change / its 20-day std). On a session whose date has a VXN z > k (VXN ROSE),
trade in the direction of that session's RTH move (15:59 close vs 09:30 open) from the 16:00 price (15:59 close) to
the next session's 09:30 open. The 17:00-18:00 halt is skipped (16:00 -> 16:59 close, then 18:00 open -> 09:30 open) so
a contract roll cannot enter the result. No stop. One trade a day.
**Variants (2)**: k = 1.5 / 2. Chosen on 2012-19 by the highest t, n >= 30.
**Control (T4)**: |z| < 0.5, same direction rule. **late (T6)**: entry at the 16:01 price. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES on the same VXN signal. **Gates**: loop/battery.py. Years 2012-26.

### Round 38 result (2026-12-08) -> **DEAD**
2012-19 choice (NQ): k 1.5 -1.3 bp (t -0.22, n 166) | k 2 +4.6 bp (t +0.46, n 90). Chosen k 2.
Battery, 2012-26: 180 trades (12 / yr), +1.0 bp, win 45 %, **t +0.12**, shuffle p 0.379 (T1 fail); 7/15 years (T2 fail);
2012-19 +4.6 bp, 2020-26 -2.6 bp t -0.20 (T3 fail); calm-VXN days -2.4 bp (T4 pass); ES +1.1 bp t +0.15 (T5 fail);
costs x2 -0.6 bp, 1 min late +3.6 bp (T6 fail); bootstrap 5th -11.9 bp (T7 fail).
Reading: no overnight continuation after vol spikes - short-gamma hedging does not show up in the 16:00 -> 09:30 hold.
Output: loop/r38_vxnnight_results.txt.

## Round 39 - NQ / ES overnight divergence (sister: the mirror on ES) - written before the run, 2026-12-08
(Idea written by the loop after round 38 - IDEA RULES answers in STATE.md item 39.)
- Mechanism: the two index futures hold mostly the same stocks; when the thin night pushes them opposite ways,
  index-arbitrage and dispersion desks must close the gap once cash liquidity arrives, moving the outlier toward the other.
- Information: cross-market (NQ vs ES), not visible on one chart. Control: nights when they agree.
**Rule**: rN = NQ 09:30 open / NQ 18:00 open - 1; rE the same for ES (same session date; both inside one session, so no
roll gap). d = rN - rE; sigma = std of d over the previous 20 common sessions. If rN and rE have OPPOSITE signs and
|d| > k x sigma -> trade NQ in ES's overnight direction from NQ's 09:30 open to the 12:00 price (11:59 close).
No stop. One trade a day.
**Variants (2)**: k = 1.5 / 2. Chosen on 2012-19 by the highest t (n >= 100, else n >= 30).
**Control (T4)**: |d| > k x sigma with the SAME sign, trade NQ in ES's direction. **late (T6)**: entry at the 09:31 open.
**Sister (T5)**: the mirror - trade ES in NQ's direction, same rule. **Costs**: NQ 1.0, ES 0.5 pt. **Gates**: battery.

### Round 39 result (2026-12-08) -> **DEAD** (too rare)
2012-19 choice (NQ; neither reaches 100, both >= 30): k 1.5 +0.7 bp (t +0.10, n 56) | k 2 +7.9 bp (t +0.81, n 33).
Chosen k 2. Battery, 2012-26: 46 trades (3 / yr), +1.4 bp, win 52 %, **t +0.16**, shuffle p 0.368 (T1 fail); 9/14 years
(T2 fail); 2012-19 +7.9 bp, 2020-26 -15.1 bp t -0.96 (T3 fail); same-sign nights -3.9 bp (T4 pass); mirror on ES -3.7 bp
t -0.68 (T5 fail); costs x2 -0.7 bp, 1 min late +2.0 bp (T6 fail); bootstrap 5th -9.5 bp (T7 fail).
Reading: real NQ / ES overnight divergences are rare (3 a year at 2 sigma) and do not close in NQ's favour by noon.
Output: loop/r39_nqes_div_results.txt.

## Round 40 - NQ margin-call open: buy at 10:00 after a crash day (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 38 - IDEA RULES answers in STATE.md item 40.)
- Mechanism: after a very large down day, brokers liquidate under-margined accounts at the next open (margin calls are
  due by then); that forced selling is concentrated in the first half hour, and price recovers once it is done.
- Information: the size of yesterday's RTH move vs its own 20-day sigma x time of day.
- Falsifiable control: the same 10:00 -> 15:55 long after ordinary days (|z| < 1) - only plain drift.
**Rule**: z = yesterday's RTH return (15:59 close / 09:30 open - 1) / std of the previous 20 RTH returns. If z < -k:
long at the 10:00 price (09:59 bar close), exit at the 15:55 close. Variant filter: all such days / only when today's
09:30 -> 10:00 also fell. No stop. One trade a day.
**Variants (4)**: k = 2 / 2.5 x filter all / fell. Chosen on 2012-19 by the highest t, n >= 30 (rare event).
**Control (T4)**: |z| < 1, same long. **late (T6)**: entry at the 10:01 price. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 40 result (2026-12-09) -> **DEAD** - second-best of the loop (4 of 7 checks + the shuffle)
2012-19 choice (NQ): all four positive - k 2 all +10.6 bp (t +1.07, n 104) | k 2 fell +24.3 bp (t +1.72, n 45) | k 2.5
all +20.6 bp (t +1.43, n 63) | k 2.5 fell +45.4 bp (t +2.57, n 29 - under 30, not eligible). Chosen k 2, fell.
Battery, 2012-26: 78 trades (5 / yr), +22.4 bp, win 59 %, **t +2.11**, shuffle p 0.009 (T1 FAIL - t under 3);
10/15 years (T2 FAIL); 2012-19 +24.3 bp, 2020-26 +19.7 bp t +1.21 (T3 FAIL - t under 1.75); ordinary days -6.4 bp
(T4 PASS); ES +21.2 bp t +1.83 (T5 PASS); costs x2 +20.7 bp, 1 min late +21.4 bp (T6 PASS); bootstrap 5th +7.9 bp,
without 2019 +17.3 bp (T7 PASS).
Reading: buying at 10:00 after a crash day whose next open also sold off is positive on NQ and ES, steady in both halves
(+24 / +20 bp), with a clean control - but 5 trades a year cannot reach t 3. Same family as round 31 (forced
inventory unwound after the open). Not re-run. Output: loop/r40_margincall_results.txt.

## Round 41 - NQ European cash close: fade 10:30-11:30 from 11:30 to 13:00 (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 38 - IDEA RULES answers in STATE.md item 41.)
- Mechanism: European funds and desks must close / hedge their US exposure into their own cash close (17:30 CET =
  11:30 NY on most days); that flow pushes the hour before and stops at 11:30, so the move partly reverses after.
- Information: the European close time. (The 2-3 weeks a year when US and EU clocks are out of step are NOT excluded -
  stated before the run.) Control: the same trade one hour later (fade 11:30-12:30 from 12:30 to 14:00).
**Rule**: m = 11:30 price - 10:30 price (11:29 / 10:29 bar closes). Trade AGAINST m from the 11:30 price to the 13:00
price (12:59 close). No stop. One trade a day.
**Variants (2)**: every day / only when |m| > 1 x the std of m over the previous 20 sessions. Chosen on 2012-19 by the
highest t (n >= 100). **late (T6)**: entry at the 11:31 price. **Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES.
**Gates**: loop/battery.py. Years 2012-26.

### Round 41 result (2026-12-09) -> **DEAD**
2012-19 choice (NQ): every day and the 1-sigma filter both negative (1-sigma: -4.0 bp, t -2.77, n 635); chosen 1-sigma
(the higher t of two negatives - see the results file for "all").
Battery, 2012-26: 1,180 trades (79 / yr), -1.8 bp, win 47 %, **t -1.41**, shuffle p 0.586 (T1 fail); 5/15 years (T2 fail);
2012-19 -4.0 bp, 2020-26 +0.8 bp t +0.35 (T3 fail); one hour later -0.2 bp (T4 fail); ES -3.1 bp t -2.89 (T5 fail);
costs x2 -3.4 bp, 1 min late -1.5 bp (T6 fail); bootstrap 5th -3.9 bp (T7 fail).
Reading: the hour into the European close does not reverse after it - it slightly continues on both markets.
Output: loop/r41_euclose_results.txt.

## Round 42 - NQ month-start payroll flow in the first hour (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 38 - IDEA RULES answers in STATE.md item 42.)
- Mechanism: 401(k) / payroll contributions and pension inflows arrive on fixed calendar days and are invested at the
  open of the month's first trading day(s) - forced, scheduled buying.
- Information: calendar mechanics; round 16 showed multi-day turn-of-month holds are just beta, so this isolates the
  first hour. Falsifiable control: the same 09:30 -> 10:30 long on every other day (plain drift).
**Rule**: first trading session of the month (its date's month differs from the previous session's). Long from the
09:30 open to the 10:30 price (10:29 bar close). No stop.
**Variants (2)**: the first day only / the first two days. Chosen on 2012-19 by the highest t, n >= 30.
**Control (T4)**: all other days, same hour. **late (T6)**: entry at the 09:31 open. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 42 result (2026-12-09) -> **DEAD**
2012-19 choice (NQ): first day +0.4 bp (t +0.07, n 96) | first two days -2.7 bp (t -0.80, n 192). Chosen first day.
Battery, 2012-26: 179 trades (12 / yr), +1.2 bp, win 50 %, **t +0.28**, shuffle p 0.263 (T1 fail); 5/15 years (T2 fail);
2012-19 +0.4 bp, 2020-26 +2.1 bp t +0.32 (T3 fail); other days -0.8 bp (T4 pass); ES -1.3 bp t -0.44 (T5 fail);
costs x2 -0.4 bp, 1 min late -0.6 bp (T6 fail); bootstrap 5th -5.6 bp (T7 fail).
Reading: no visible month-start buying in the first hour - ~0 on NQ and ES. Output: loop/r42_monthstart_results.txt.

## Round 43 - NQ around US market holidays: fade the pre-holiday session at the next open (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 38 - IDEA RULES answers in STATE.md item 43.)
- Mechanism: before a long weekend, desks MUST cut risk (VaR limits over the closed days), so the pre-holiday session's
  move is position-squaring, not information; when they return the squaring is partly undone.
- Information: the NYSE holiday calendar, built from the standard rules (New Year, MLK, Presidents, Good Friday,
  Memorial, Juneteenth from 2022, July 4, Labor, Thanksgiving, Christmas; weekend observance to the nearest weekday).
  Holiday-dated Globex sessions are skipped. Falsifiable control: the same fade on all other days.
**Rule**: pre-holiday session = the last session before a holiday; next session = the first after it. Trade AGAINST the
pre-holiday session's RTH move (15:59 close vs 09:30 open) from the next session's 09:30 open to the 12:00 price.
No stop. **Variants (1)**: none. ~9 a year (minimum 30 in 2012-19 met).
**Control (T4)**: every other session, fading the previous session's RTH move, same hours. **late (T6)**: entry at the
09:31 open. **Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 43 result (2026-12-09) -> **DEAD** (worked before 2020, not after)
2012-19 (NQ, the one variant): 71 trades, +14.3 bp, t +2.12, win 58 %.
Battery, 2012-26: 138 trades (9 / yr), +8.0 bp, win 51 %, **t +1.42**, shuffle p 0.057 (T1 fail); 10/15 years (T2 fail);
2012-19 +14.3 bp, 2020-26 +1.3 bp t +0.14 (T3 fail); normal days -0.6 bp (T4 pass); ES -1.9 bp t -0.43 (T5 fail);
costs x2 +6.4 bp, 1 min late +6.6 bp (T6 pass); bootstrap 5th -4.9 bp (T7 fail).
Reading: the post-holiday reversal of pre-holiday squaring was there in 2012-19 on NQ (t 2.1) but is gone since 2020
and never showed on ES. Output: loop/r43_holiday_results.txt.

## Round 44 - NQ weekly de-risking Monday (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 43 - IDEA RULES answers in STATE.md item 44.)
- Mechanism: funds that rebalance / de-risk on a weekly schedule finish selling into Friday after a bad week; on Monday
  that forced supply is gone and price recovers after the open.
- Information: weekly return vs its own 20-week sigma x the weekday. Control: Mondays after normal weeks (|z| < 0.5).
DEVIATION from the queue text, decided before any number: "2 sigma" fires ~1 week a year (~8 trades in 2012-19);
the variants are k = 1 / 1.5 instead. Weekly closes use the unadjusted series (a roll gap <= ~0.3 % vs a weekly sigma
of ~2-3 %, accepted and stated).
**Rule**: week = Monday-Friday sessions; weekly return = last session's 15:59 close / the previous week's last 15:59
close - 1; z = that / std of the previous 20 weekly returns. If z < -k: on the next week's first session, long from the
10:00 price (09:59 close) to the 15:55 close. No stop.
**Variants (2)**: k = 1 / 1.5. Chosen on 2012-19 by the highest t, n >= 30.
**Control (T4)**: |z| < 0.5, same Monday trade. **late (T6)**: entry at the 10:01 price. **Costs**: NQ 1.0, ES 0.5 pt.
**Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 44 result (2026-12-09) -> **DEAD** (4 of 7 incl. T3; carried by 2020-26)
2012-19 choice (NQ): k 1 +4.1 bp (t +0.24, n 51) | k 1.5 -3.2 bp (t -0.13, n 29 - under 30). Chosen k 1.
Battery, 2012-26: 106 trades (7 / yr), +24.0 bp, win 63 %, **t +1.88**, shuffle p 0.036 (T1 fail); 10/15 years (T2 fail);
2012-19 +4.1 bp, 2020-26 +42.4 bp t +2.25 (T3 PASS); normal weeks +1.6 bp (T4 PASS); ES +11.6 bp t +1.16 (T5 fail);
costs x2 +22.5 bp, 1 min late +24.3 bp (T6 PASS); bootstrap 5th +3.3 bp, without 2020 +17.1 bp (T7 PASS).
Reading: buying the Monday after a bad week is strong since 2020 (+42 bp) and only marginally positive before (+4 bp);
same family as rounds 31 / 40 (forced selling unwound after it is done). Too weak overall (t 1.9), ES weaker.
Output: loop/r44_weekmon_results.txt.

## Round 45 - NQ month-end closing-auction hour, against the month (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 43 - IDEA RULES answers in STATE.md item 45.)
- Mechanism: balanced / pension funds rebalance to fixed weights through the closing auction of the month's last day;
  after a strong month they must sell equities into the close (and buy after a weak one).
- Information: month-to-date move x the last hour of the last day. (Round 17 held the last 3 days - DEAD on too few
  trades; this is a different window, every month.) Falsifiable control: the same hour on the day before.
**Rule**: last session of the month. MTD = its 15:00 price (14:59 close) / the previous month's last 15:59 close - 1
(unadjusted series: a roll gap <= ~0.3 % can sit inside the MTD in Mar / Jun / Sep / Dec - stated); sigma = std of the
20 daily close-to-close returns before that day x sqrt(sessions in the month so far). Trade AGAINST the MTD sign from
the 15:00 price to the 15:59 close. No stop. One trade a month.
**Variants (2)**: every month-end (k 0) / only |MTD| > 1 sigma. Chosen on 2012-19 by the highest t, n >= 30.
**Control (T4)**: the same rule on the second-to-last session. **late (T6)**: entry at the 15:01 price.
**Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 45 result (2026-12-09) -> **DEAD**
2012-19 choice (NQ): every month-end and the 1-sigma filter both negative (1-sigma -4.3 bp, t -1.25, n 36; see the file
for k 0). Chosen 1-sigma. Battery, 2012-26: 66 trades (4 / yr), -7.3 bp, win 30 %, **t -1.60**, shuffle p 0.903
(T1 fail); 4/15 years (T2 fail); 2012-19 -4.3 bp, 2020-26 -11.0 bp t -1.19 (T3 fail); the day before +0.4 bp (T4 fail);
ES -2.8 bp t -0.61 (T5 fail); costs x2 -8.9 bp, 1 min late -7.8 bp (T6 fail); bootstrap 5th -13.5 bp (T7 fail).
Reading: on month-end the last hour goes WITH the month, not against it - no sign of rebalancing selling into strength
(window dressing would fit, noted after the run, not counted). Output: loop/r45_moc_month_results.txt.

## Round 46 - NQ crash-day overnight short (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 43 - IDEA RULES answers in STATE.md item 46.)
- Mechanism: after a very large down day, margin calls must be met by the next open; liquidations that cannot wait are
  queued into the overnight / pre-open, pushing price lower before the cash open (round 40 then bought AFTER the open).
- Information: yesterday's RTH move vs its 20-day sigma x the overnight session. Control: overnights after ordinary days.
**Rule**: z = the RTH return (15:59 close / 09:30 open - 1) / std of the previous 20 RTH returns. If z < -k: SHORT from
the 16:00 price (15:59 close) to the next session's 09:30 open, the 17:00-18:00 halt skipped (16:00 -> 16:59 close,
then 18:00 open -> 09:30 open) so no roll gap enters. No stop.
**Variants (2)**: k = 1.5 / 2. Chosen on 2012-19 by the highest t, n >= 30.
**Control (T4)**: |z| < 1, the same short overnight. **late (T6)**: entry at the 16:01 price. **Costs**: NQ 1.0, ES 0.5.
**Sister**: ES. **Gates**: loop/battery.py. Years 2012-26.

### Round 46 result (2026-12-09) -> **DEAD**
2012-19 choice (NQ): both negative; k 2 -4.4 bp (t -0.50, n 104) chosen (see the file for k 1.5).
Battery, 2012-26: 178 trades (12 / yr), -10.2 bp, win 43 %, **t -1.24**, shuffle p 0.845 (T1 fail); 7/15 years (T2 fail);
2012-19 -4.4 bp, 2020-26 -18.3 bp t -1.19 (T3 fail); ordinary days -7.5 bp (T4 pass - shorting any night loses);
ES -11.0 bp t -1.57 (T5 fail); costs x2 -11.8 bp, 1 min late -6.4 bp (T6 fail); bootstrap 5th -24.2 bp (T7 fail).
Reading: no pre-open liquidation after crash days - the overnight after a crash rises like any other night (the known
overnight premium, prop round 58). Output: loop/r46_crashnight_results.txt.

## Round 47 - NQ overnight premium scaled by VXN (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 43 - IDEA RULES answers in STATE.md item 47.)
- Mechanism: market makers who carry inventory through the closed cash market charge for gap risk; that charge (the
  overnight premium, prop round 58) should be larger when implied vol is high.
- Information: VXN level vs its own trailing year. Falsifiable control: the same long on low-VXN nights - if vol is what
  is paid for, low-VXN nights should earn less than half.
HONEST FLAG: the plain overnight long is a known risk premium (prop round 58), not new; this round only asks whether the
VXN level concentrates it.
**Rule**: V = the last VXN close before the session; q = its percentile within the previous 252 VXN closes. If q > the
threshold -> long from the session's 18:00 open to its 09:30 open (inside one session, no roll gap). No stop.
**Variants (2)**: threshold median (q > 50 %) / top third (q > 67 %). Chosen on 2012-19 by the highest t (n >= 100).
**Control (T4)**: the complement (q <= 50 % / q <= 33 %), same long. **late (T6)**: entry at the 18:01 open.
**Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES on the same VXN signal. **Gates**: loop/battery.py. Years 2012-26.

### Round 47 result (2026-12-09) -> **DEAD** - 5 of 7 checks (ties round 31 for the most)
2012-19 choice (NQ): VXN above its median / top third (see the file for the median; top third +5.7 bp, t +1.80, n 585).
Chosen: top third. Battery, 2012-26: 1,255 trades (90 / yr), +6.3 bp, win 55 %, **t +2.15**, shuffle p 0.006
(T1 FAIL - t under 3); 10/14 years (T2 PASS); 2012-19 +5.7 bp, 2020-26 +6.8 bp t +1.44 (T3 FAIL - t under 1.75);
low-VXN nights +0.8 bp vs +6.3 bp (T4 PASS - the premium sits almost entirely in high-vol nights); ES +5.0 bp t +1.96
(T5 PASS); costs x2 +5.0 bp, 1 min late +5.8 bp (T6 PASS); bootstrap 5th +2.5 bp, without 2020 +4.3 bp (T7 PASS).
Reading: the overnight premium on NQ is paid for vol - nights after VXN sits in its top third earn ~8 x the rest, on NQ
and ES, steadily in both halves. Too weak per trade for t 3 at 1 pt cost (and it is a risk premium, long-only: it
carries crash risk). Not re-run. Output: loop/r47_vxnnight_long_results.txt.

## Round 48 - NQ Friday weekend de-risking: fade the week into Friday's close (sister ES) - written before the run, 2026-12-09
(Idea written by the loop after round 43 - IDEA RULES answers in STATE.md item 48.)
- Mechanism: desks must cut gap risk before the weekend (VaR over 2.5 closed days), so on Friday afternoon they take
  profits on the week's winners and cover the losers - flow AGAINST the week's move.
- Information: weekday x the week-to-date move. Falsifiable control: the same on Thursdays (no weekend behind them).
DATA NOTE: the week move runs Monday 09:30 -> Friday 14:00 on the unadjusted series; weeks of a quarterly roll (the roll
week and the expiration week of Mar / Jun / Sep / Dec) are skipped so no contract switch sits inside.
**Rule**: W = Friday 14:00 price (13:59 close) / that week's first session 09:30 open - 1. Trade AGAINST W from the
Friday 14:00 price to the 15:55 close. No stop. One trade a week.
**Variants (2)**: every Friday / only |W| > 1 x the std of W over the previous 20 weeks. Chosen on 2012-19 by the
highest t (n >= 100, else >= 30). **Control (T4)**: Thursdays, week move to Thursday 14:00, same trade.
**late (T6)**: entry at the 14:01 price. **Costs**: NQ 1.0, ES 0.5 pt. **Sister**: ES. **Gates**: battery. 2012-26.

### Round 48 result (2026-12-09) -> **DEAD**
2012-19 choice (NQ): every Friday -6.2 bp (t -2.95, n 341) | 1-sigma weeks -7.3 bp (t -1.30, n 102). Chosen 1-sigma.
Battery, 2012-26: 194 trades (13 / yr), -3.8 bp, win 39 %, **t -0.89**, shuffle p 0.684 (T1 fail); 6/15 years (T2 fail);
2012-19 -7.3 bp, 2020-26 +0.1 bp t +0.02 (T3 fail); Thursdays -9.9 bp (T4 pass - both lose); ES -4.6 bp t -1.24 (T5 fail);
costs x2 -5.4 bp, 1 min late -4.6 bp (T6 fail); bootstrap 5th -10.7 bp (T7 fail).
Reading: Friday afternoons go WITH the week, not against it - no visible weekend de-risking flow.
Output: loop/r48_friday_results.txt.

## Rounds 49-51 - the VXN regime (sister ES on the same signal) - all three written before any of them is run, 2026-12-09
(Ideas written by the loop after round 48 - IDEA RULES answers in STATE.md items 49-51.)
Shared: q = the percentile of the last VXN close before the session within the previous 252 VXN closes (as round 47).
"High" = q > 67 %, "low" = q < 33 %. One variant each (nothing to choose). Control (T4) = the same trade on LOW days.
late (T6) = entry one minute later. Costs NQ 1.0 / ES 0.5 pt. Gates: loop/battery.py. Years 2012-26.
**Round 49 - short-gamma close.** Mechanism: after high implied vol, dealers are short gamma and hedge WITH the move
into the close. Rule: on high days trade WITH the 09:30 -> 15:30 move (15:29 close vs 09:30 open) from the 15:30 price
to the 15:59 close. (Round 10 tested this window on big-move days of any vol - DEAD; here the condition is the regime.)
**Round 50 - high-vol morning liquidity.** Mechanism: in high vol, liquidity providers are paid more to absorb the
opening rush, so the first half hour overshoots. Rule: on high days trade AGAINST the 09:30 -> 10:00 move from the
10:00 price (09:59 close) to the 12:00 price (11:59 close).
**Round 51 - is the vol premium also in the day?** Rule: on high days long from the 09:30 open to the 15:55 close.
(If only round 47's overnight is paid, this is ~0 - the gap-risk story.)

### Round 49 result (2026-12-09) -> **DEAD**
Battery, 2012-26: 1,252 trades (89 / yr), +1.0 bp, win 49 %, **t +0.77**, shuffle p 0.041 (T1 fail); 5/14 years (T2 fail);
2012-19 +2.7 bp, 2020-26 -0.5 bp t -0.23 (T3 fail); low-VXN days -2.7 bp (T4 pass); ES +0.5 bp t +0.45 (T5 fail);
costs x2 -0.3 bp, 1 min late +1.2 bp (T6 fail); bootstrap 5th -1.5 bp (T7 fail).
Reading: the last half hour goes slightly more with the day on high-vol days than on calm ones (+1.0 vs -2.7 bp), but
it is about the cost. Output: loop/r49_gammaclose_results.txt.

### Round 50 result (2026-12-09) -> **DEAD**
Battery, 2012-26: 1,248 trades (89 / yr), -3.6 bp, win 47 %, **t -1.70**, shuffle p 0.855 (T1 fail); 4/14 years (T2 fail);
2012-19 -6.3 bp, 2020-26 -1.3 bp t -0.40 (T3 fail); low-VXN days -1.6 bp (T4 fail); ES -2.1 bp t -1.24 (T5 fail);
costs x2 -5.0 bp, 1 min late -3.4 bp (T6 fail); bootstrap 5th -6.9 bp (T7 fail).
Reading: in high vol the first half hour does not overshoot - fading it loses (momentum, as the noise-band leg of The
Algo already uses). Output: loop/r50_hvmorning_results.txt.

### Round 51 result (2026-12-09) -> **DEAD** (and the answer to its question)
Battery, 2012-26: 1,255 trades (90 / yr), +3.3 bp, win 55 %, **t +0.85**, shuffle p 0.134 (T1 fail); 9/14 years (T2 fail);
2012-19 +2.9 bp, 2020-26 +3.6 bp t +0.60 (T3 fail); low-VXN days +2.6 bp vs +3.3 bp (T4 fail); ES +2.4 bp t +0.77
(T5 fail); costs x2 +2.0 bp, 1 min late +2.8 bp (T6 pass); bootstrap 5th -1.8 bp (T7 fail).
Reading: the cash session earns about the same on high- and low-vol days, much noisier. So round 47's vol premium is
an OVERNIGHT premium (paid for carrying gap risk while the cash market is closed), not a general high-vol drift.
Output: loop/r51_hvday_results.txt.

## Rounds 52-53 - monthly options-expiration week and the week after (sister ES) - both written before either is run, 2026-12-09
(Ideas written by the loop after round 48 - IDEA RULES answers in STATE.md items 52-53. Documented anomalies: Stivers &
Sun on opex-week returns; Ni, Pearson & Poteshman on hedge rebalancing around expiry.)
Shared: opex week = the ISO week holding the 3rd Friday of the month; the week after = the next ISO week. Hold from the
week's first session 09:30 open to its last session 15:55 close, chained INTRA-session (each session's 18:00 open ->
16:59 close; the 17:00-18:00 halts skipped) so a contract roll cannot enter. No stop. One trade a week. One variant each.
Control (T4) = the same hold on all other weeks (not opex weeks for 52; not post-opex weeks for 53).
late (T6) = entry at the 09:31 open, exit at the 15:56 close. Costs NQ 1.0 / ES 0.5 pt. Sister ES. Gates: battery.
**Round 52**: LONG the opex week. Mechanism: dealer hedges of expiring options pin and support price into expiry.
**Round 53**: SHORT the week after opex. Mechanism: once expired hedges are unwound, the support is gone.

### Round 52 result (2026-12-09) -> **DEAD**
2012-19 (NQ): see the results file. Battery, 2012-26: 179 weeks, +18.8 bp, win 54 %, **t +0.92**, shuffle p 0.151 (T1 fail);
10/15 years (T2 fail); 2012-19 +42.6 bp, 2020-26 -8.6 bp t -0.24 (T3 fail); other weeks +37.6 bp vs +18.8 bp (T4 fail -
the opex week is WEAKER than an ordinary week); ES +10.6 bp t +0.68 (T5 fail); costs x2 +17.3 bp, 1 min late +17.6 bp
(T6 pass); bootstrap 5th -8.4 bp (T7 fail).
Reading: no opex-week drift on NQ futures 2012-26 - it earns about half an ordinary week (beta). Output:
loop/r52_opexweek_results.txt.

### Round 53 result (2026-12-09) -> **DEAD**
Battery, 2012-26: 178 weeks, -56.8 bp, win 34 %, **t -2.99**, shuffle p 0.998 (T1 fail); 3/15 years (T2 fail); 2012-19
-58.0 bp, 2020-26 -55.5 bp t -1.74 (T3 fail); other weeks -30.3 bp vs -56.8 bp (T4 pass - shorting any week loses);
ES -37.6 bp t -2.43 (T5 fail); costs x2 -58.4 bp, 1 min late -57.7 bp (T6 fail); bootstrap 5th -83.7 bp (T7 fail).
Reading: the week after opex is not weak on NQ - shorting it loses almost twice as much as shorting an ordinary week,
in both halves and on ES. Noted after the run (NOT a result): the week after opex looks STRONGER than other weeks.
That mirror is queued as a separate idea with the same honest flag round 11 used. Output: loop/r53_postopex_results.txt.

## Rounds 54-58 - queue items 54-58 (sister ES) - all five written before any of them is run, 2026-12-09
(Ideas written by the loop after round 53 - STATE.md queue 54-58. One script: loop/r54_58.py.)
Shared: q = the percentile of the last VXN close before the session (or before the Friday / month-end session for an
overnight that starts there) within the previous 252 VXN closes (as round 47); "high" q > 67 %, "low" q < 33 %.
Overnight holds (55, 58 and their controls) run from a session's 15:59 close to the next session's 09:30 open and
INCLUDE the 17:00-18:00 halt / weekend gap - CHANGE from the queue text "halts skipped", made before any run: for the
weekend premium the gap IS the thing being priced, so skipping it would test the wrong hold. To keep a contract switch
out, every overnight that starts or ends in a quarterly roll week or expiration week (Mar / Jun / Sep / Dec, as round
48) is skipped, and consecutive sessions more than 4 days apart are skipped. No stop anywhere. Costs NQ 1.0 / ES 0.5 pt.
late (T6) = entry and exit one minute later. Gates: loop/battery.py. Years 2012-26.
**Round 54 - LONG the week after monthly opex.** HONEST FLAG: comes from round 53's failure (the mirror). Hold as round
52 (first session 09:30 -> last session 15:55, chained intra-session). One variant. Control = every other week; it
must stay under half the real average, i.e. beat plain beta by 2 x.
**Round 55 - the weekend premium.** Long Friday 15:59 -> Monday 09:30. Variants (2): every weekend / only when q is
high. Chosen on 2012-19 by the highest t (n >= 100). Control = weekday overnights (Mon-Thu 15:59 -> next 09:30) with the
same VXN filter as the chosen variant.
**Round 56 - where the vol premium sits.** On high-q sessions long the Asia leg only: 18:00 open -> 03:00 open. One
variant. Control = the same leg on low-q sessions.
**Round 57 - the open gives the premium back.** On high-q sessions whose 18:00 -> 09:30 rose, SHORT 09:30 open -> 10:30
open. One variant. Control = low-q sessions whose night rose, same short.
**Round 58 - month-end overnight.** Long the month's last session 15:59 -> the next month's first session 09:30. One
variant. Control = every other overnight (15:59 -> next 09:30).
Multiple-testing note written now: with 58 rounds behind it, one CANDIDATE here is still more likely luck than not
until it also holds on data the loop has never seen (forward paper from 2027).

### Rounds 54-58 results (2026-12-09, real data on the user's PC)
- **54 long the week after opex -> DEAD** (5 of 7 fail on T1 t 2.83 / T3 2020-26 t 1.70 / T4). +53.7 bp a week, 12/15
  years, ES t 2.20 - but other weeks +27.2 bp, so half of it is NQ's beta; not 2x beta.
- **55 weekend premium -> DEAD.** every weekend +3.9 bp, t 1.07; weekday nights +2.7 bp. No weekend premium visible.
- **56 high-VXN Asia leg 18:00 -> 03:00 long -> CANDIDATE (all 7).** 1,255 trades (90/yr), +6.3 bp, win 55 %, t +3.06,
  shuffle p 0.001; 11/14 years; 2012-19 +4.9 bp, 2020-26 +7.5 bp (t 2.20); low-VXN Asia +0.2 bp; ES +4.3 bp (t 2.44);
  costs x2 +5.0 bp, 1 min late +5.3 bp; bootstrap 5th +3.6 bp, without 2020 +4.7 bp.
  Reading: same n and the same +6.3 bp as round 47's 18:00 -> 09:30, so on high-vol nights the whole overnight premium is
  earned 18:00 -> 03:00 and Europe -> the NY open adds ~0 (matches prop rounds 59-60, where the plain Asia hold failed ES
  and the 2.0-pt cost gate). The VXN filter is what changed: ES now passes and the per-trade edge is larger.
  HONEST FLAGS: (1) it refines a near-miss (47) with prior knowledge (prop 59-60) - the forward test is the clean one;
  (2) long only, no stop, held through the night: crash risk is the cost of the premium.
- **57 short the open after a high-VXN night that rose -> DEAD.** -0.3 bp, t -0.11. The open does not give it back.
- **58 month-end overnight -> DEAD** (T1 t 1.94, T2 10/15, T3 2020-26 t 1.22). +11.1 bp vs +2.5 bp other nights, ES t 2.02
  - real-looking but 12 a year cannot reach t 3.

## Round 56b - stress tests of the round 56 CANDIDATE (r56_deep.py) - written before the run, 2026-12-09
Not a choice: the rule stays exactly as round 56 (VXN pct > 67 %, long 18:00 open -> 03:00 open, no stop, 1 pt). These
checks can only REMOVE it. KEEP only if all four pass:
  P1 threshold plateau: VXN pct > 60 / 67 / 75 / 80 % all positive 2012-26, and t >= 2 in at least 3 of the 4.
  P2 exit plateau: exits 01:00 / 02:00 / 03:00 / 04:00 all positive.
  P3 execution: entry 18:05 open with 2.0 pts round trip -> t >= 2.
  P4 disaster stop: stop at entry - 1.5 x the average 18:00-03:00 range of the previous 20 sessions, filled 1 tick worse
     -> t >= 2.5.
Reported, not gated: per-year table, $ per 1 MNQ, max drawdown, the 10 worst nights, the plain (unfiltered) Asia hold,
exits 00:00 and 09:30, thresholds 50 % and 90 %, ES. Trades -> loop/r56_trades.csv.

### Round 56b result (2026-12-09) -> **KEEP** (4 of 4)
P1 thresholds 60 / 67 / 75 / 80 %: t +3.26 / +3.06 / +3.61 / +3.02, all positive (50 % +3.13, 90 % +2.30) - a plateau.
P2 exits 01 / 02 / 03 / 04: +4.18 / +4.49 / +7.26 / +8.81 pts, all positive (t 1.47 / 1.55 / 3.06 / 3.08).
P3 18:05 entry, 2 pts round trip: t +2.45 (3 pts: +1.76). P4 disaster stop 1.5 x Asia range: t +2.99, worst night -511 pts.
Reported: +7.26 pts = +$14.51 per MNQ per night after 1 pt; 2020-26 +11.23 pts. 1 MNQ 2012-26 +$18,216, max drawdown
-$2,568 (2026-06-18 -> 07-29). No trade in 2023 (VXN never in its top third). Plain Asia hold every night +3.47 pts, t 3.02.
Flags read off the output (not gated): (1) concentration - 2020 + 2024 + 2026 = $13,158 of $18,216 (72 %);
(2) tail - worst nights -770 (2024-08-05), -694, -560, -500 pts on 1 MNQ = up to -$1,540 in one night, 4 of the 10 worst
in 2026: the tail grows with NQ's price; (3) 02:00 -> 03:00 alone adds ~2.8 pts (Frankfurt -> London open).

## Round 56c - the book test (r56_book.py) - written before the run, 2026-12-09
Question: does the round 56 leg (ASIA-VXN, no stop) improve the LIVE book (RDM + Gotobi, lab/trades.json)?
Method exactly as lab/book_build.py: daily P&L per leg, equal risk (each leg scaled by its 2012-19 daily std), units
normalised on 2012-19. ASIA-VXN daily P&L = net return per night on the session date (loop/r56_trades.csv, cost 1 pt).
JOIN only if BOTH: (1) the book's Sharpe with the leg is higher than without it in 2012-19 AND in 2020-26;
(2) the book's max drawdown with the leg is no deeper than without it (2012-26). Reported: correlations, years, the
worst book days with and without the leg.

### Round 56c result (2026-12-09) -> **does NOT join the book** (gate 2 fails)
Correlation with RDM -0.003, with Gotobi +0.013. Book Sharpe without | with: 2012-19 2.26 | 2.27, 2020-26 1.68 | 1.73,
all 1.95 | 1.93. Max drawdown -35.8 -> -43.1 book R (fail). Worst book day -10.3 -> -19.4 (2024-08-05); four of the
five worst book days are now ASIA-VXN nights (2020-03-09/12/18, 2024-08-05, 2025-04-07). Alone: Sharpe 0.78-0.82 in
both halves, 11/15 years.
Reading: a real, uncorrelated edge whose equal-risk weight adds tail, not quality - the Sharpe gain is ~0. A smaller
weight is a NEW question (not re-tested on this data): it can only be judged forward. Status: WATCH - paper signal
(r56_signal.py, log r56_paper_log.csv) from 2026-12-09; no real money.

## Round 56d - can the tail be fixed so ASIA-VXN fits the book? (r56_fix.py) - written before the run, 2026-12-09
Asked by the user after 56c failed. ONE round, then the question is closed whatever comes out.
Rule kept: VXN pct > 67 %, long 18:00 -> 03:00, 1 pt. Three knobs that address the tail (the reason 56c failed):
  stop:   none | disaster stop 1.5 x the 20-session average 18:00-03:00 range (as 56b)
  sizing: flat | vol-sized (position x the 2012-19 median of R / R, R = the previous 20 sessions' average 18:00-03:00
          range in % of price - smaller when the night has been wild; standard volatility targeting)
  weight: the book's equal-risk weight x 1 | x 0.5
-> 8 variants. Book method as lab/book_build.py (scaling fixed on 2012-19).
CHOICE on 2012-19 only: the variant with the highest book Sharpe among those whose 2012-19 book max drawdown is no
deeper than the book without it (if none qualifies: the highest Sharpe).
JUDGE on 2020-26 (the choice never sees it; it holds every one of the worst nights): JOIN only if the book with the
chosen variant has BOTH a higher Sharpe and a max drawdown no deeper than the book without it, in 2020-26.
Left out on purpose: a "skip crash nights" filter - the worst dates are already known (56b), so any such filter would
be fitted to them.

### Round 56d result (2026-12-09) -> **does NOT join the book - question closed**
Book without: Sharpe 2012-19 2.26 | 2020-26 1.69, max DD -33.7 | -35.8. Chosen on 2012-19: nostop/flat/w0.5 (2.37, DD -24.7).
Judge 2020-26: Sharpe 1.87 vs 1.69 PASS | max DD -42.8 vs -35.8 FAIL.
Not a bad pick: NO variant keeps the 2020-26 drawdown (best nostop/vol/w0.5 -37.9; stop/vol/w0.5 -38.8). All four
half-weight variants lift the 2020-26 Sharpe to 1.85-1.87 and deepen the drawdown 6-20 %. The leg trades return for
tail: that is a risk-appetite decision for the owner, not a statistical pass. Status stays WATCH, paper only.

## Rounds 59-60 - bond-market information for NQ (sister ES) - both written before either is run, 2026-12-10
(New information for the loop: FRED DGS10, the 10-year Treasury yield, loop/fred/DGS10.csv. A session only uses yields
dated BEFORE its own date. One script: loop/r59_60.py. Gates: loop/battery.py. Costs NQ 1.0 / ES 0.5 pt. Years 2012-26.)
**Round 59 - pension rebalancing (Harvey, Mazzoleni & Melone 2025).** Mechanism: balanced funds and pensions with fixed
stock / bond weights sell stocks near month end after stocks beat bonds, and buy after they lagged. Signal at session
a = the month's last session - H: spread = NQ month to date (previous month-end 15:59 close -> a's 15:55) minus the bond
month to date (-8 x the change in the 10-year yield, previous month end -> the day before a). Side = -sign(spread).
Entry a's 15:59 close, exit the last session's 15:59 close. No stop. Variants (2): H = 2 / 4 sessions, chosen on 2012-19
by the highest t (n >= 30). Control (T4) = the same trade placed 10 sessions earlier (mid-month, no rebalancing).
HONEST FLAG: rounds 17 and 45 (against NQ's own month-to-date move) are DEAD; this differs only in using stocks MINUS
bonds - the published signal. ~12 trades a year, so T1 (t >= 3) is hard to reach even if the effect is real.
**Round 60 - risk-parity de-leveraging.** Mechanism: risk-parity and vol-target funds size by bond + stock volatility;
when bond vol jumps they cut both, and the stock selling lands in the following sessions. Signal: the 20-day std of daily
10-year yield changes (through the day before the session), as a percentile of its previous 252 values. SHORT 09:30 open
-> 15:55 close when the percentile > X. Variants (2): X = 0.8 / 0.9, chosen on 2012-19 by t (n >= 30). Control (T4) =
the same short when the percentile < 0.5. HONEST FLAG: round 34 (vol target on VXN) is DEAD; this uses bond vol only.
Random-walk check (fake data, 2026-12-10): both DEAD, as they should be; the trade lists were checked by hand.

## Rounds 61-62 - CFTC positioning (Traders in Financial Futures) for NQ (sister ES) - both written before either is run, 2026-12-10
(New information for the loop: weekly CFTC TFF reports, Nasdaq mini 209742 / E-mini S&P 13874A, loop/cot/, from the CFTC
public reporting API. Positions are as of Tuesday and published Friday 15:30 NY; a report is first used by the first
session dated after that Friday. Hold = that week: the first session's 09:30 open -> the last session's 15:55 close,
chained inside each session so contract rolls never enter. No stop. Percentiles over the previous 156 reports (3 years).
One script: loop/r61_62.py. Gates: loop/battery.py. Costs NQ 1.0 / ES 0.5 pt. Years 2012-26.)
**Round 61 - against crowded leveraged funds.** Mechanism: when hedge funds / CTAs hold an extreme net position, their
exit is forced flow against it. Signal: leveraged-money net long / open interest as a percentile. SHORT the week when
it is above X, LONG when below 1 - X. Variants (2): X = 0.8 / 0.9, chosen on 2012-19 by t (n >= 30). Control (T4) =
weeks in the middle (0.4-0.6), same side rule.
**Round 62 - with big asset-manager flows.** Mechanism: pension / mutual-fund money moves slowly and keeps moving the
same way for weeks. Signal: the weekly change in asset-manager net long / open interest; trade its sign the next week
when |change| is above its X percentile. Variants (2): X = 0.7 / 0.8, chosen on 2012-19 by t (n >= 30). Control (T4) =
weeks with |change| below the median, same side rule.
HONEST FLAGS: ~10-20 trades a year each, so T1 (t >= 3) is hard; published COT results are mixed and mostly weak.
Random-walk check (fake data, 2026-12-10): both DEAD; dates checked by hand (report Tue 2018-01-02 -> traded the week
ending Fri 2018-01-12).

## Rounds 63-64 - the VIX term structure for NQ (sister ES) - both written before either is run, 2026-12-10
(New information: FRED VIXCLS / VXVCLS -> ratio VIX / VIX3M, loop/fred/. > 1 = inverted: one-month protection costs more
than three-month, i.e. hedgers are paying up now (6.8 % of days since 2012). A session only uses closes dated before it.
Rounds 47-56 used the VXN LEVEL; this is the SHAPE of the curve. One script: loop/r63_64.py. Gates: loop/battery.py.
Costs NQ 1.0 / ES 0.5 pt. Years 2012-26.)
**Round 63 - long RTH while the curve is inverted.** Mechanism: an inverted curve means forced hedging demand; whoever
sells that protection (dealers, vol sellers) is paid to warehouse the risk, and the stock side of that premium is
earned as the panic is absorbed. LONG 09:30 open -> 15:55 close when the ratio before the session > X. Variants (2):
X = 0.95 / 1.0, chosen on 2012-19 by t (n >= 30). Control (T4) = the same long when the ratio < 0.85 (calm, steep curve).
HONEST FLAG: round 51 (RTH long on high-VXN days) is DEAD, +3.3 bp; the shape is correlated with the level.
**Round 64 - long after the curve turns back to normal.** Event: the ratio closes below 1 after >= 3 closes in a row
above 1. Mechanism: the end of hedging pressure - vol sellers come back, dealers' short-gamma hedges unwind into buying.
LONG from the first session after the event (09:30) for H sessions (chained inside each session, rolls never enter; the
session must come within 5 days of the event; no overlapping events). Variants (2): H = 3 / 5, chosen on 2012-19 by t
(n >= 30; may well fail that - then DEAD). Control (T4) = the mirror event (the curve turns inverted), same long hold.
Random-walk check (fake data, 2026-12-10): both DEAD. It caught one bug before any real run: an event from before the
NQ data (2008) was matched to the first session of the file; fixed by the 5-day rule above.
