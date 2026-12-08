# Loop state

Rounds done: 0 | variants tested: 0 | DEAD 0 | LEAD 0 | CANDIDATE 0
Best so far: -

## FOCUS (user, 08.12.2026): TIME x PRICE and AVP first. PIVOT RULE: after 12 focus rounds with no LEAD or CANDIDATE,
## move to the "AFTER PIVOT" ideas. Market NQ, sister ES, unless the idea says otherwise. Data from 2011 (choose 2012-19).
## Known AVP history (prop/RESULTS.md rounds 31-38, 53): zones matter since 2023 (beat moved zones 20/20) but 2011-22
## is negative -> under T3 (2012-19 must be positive) an AVP rule needs something NEW, not the same pierce trade again.

## QUEUE (top = next)
1. TIME-PRICE - Market Profile 80 % rule: RTH opens OUTSIDE yesterday's value area (70 % volume) and two 30-min closes
   come back INSIDE -> trade to the other side of the value area, stop beyond the open, out 15:55. Control: opens outside
   with no return. Variants: VA 68 / 70 %, 1 or 2 periods inside, exit at the far edge or 15:55.
2. TIME-PRICE - Initial Balance (09:30-10:30): first break of the IB after 10:30 -> go with it to 1.5 x / 2 x IB or 15:55;
   stop = IB midpoint. Control: breaks before 10:30 excluded / opposite side. Variants: break time windows 10:30-12 / 12-14.
3. TIME-PRICE - naked POC magnet: yesterday's RTH POC not touched by 10:00 -> trade toward it 10:00, target the POC,
   stop = distance x 1, out 12:00. Control: POCs already touched. Variants: POC of 1 / 2 / 3 days back.
4. TIME-PRICE - overnight extreme: RTH reaches the overnight (18:00-09:30) high or low in the first 60 min -> fade it,
   stop 0.25 x overnight range beyond, target the overnight midpoint, out 12:00. Control: touches after 12:00.
5. TIME-PRICE - 15:00 VWAP stretch: at 15:00, price > k x the day's 1-min sigma away from RTH VWAP -> trade back to
   VWAP, out 15:55. k = 1 / 1.5 / 2. Control: same stretch at 13:00 (does the late time matter?).
6. TIME-PRICE - time at price: a 60-min window (10:30-14:30) where the whole range < 0.3 x 20-day RTH range (balance)
   -> trade the first 5-min close outside it, stop = the other side, out 15:55. Control: same with the side reversed.
7. AVP - acceptance not touch: price CLOSES 3 x 5-min bars inside an AVP zone (acceptance) between 10:00-12:00 -> trade
   toward the next zone, stop beyond the far edge. Control: zones moved 0.5 S. (New: acceptance, not the pierce.)
8. AVP - weekly zones: AVP ladder built from the last 5 sessions; first RTH touch Monday-Wednesday -> fade, 0.4 S stop,
   1.5 x target. Control: moved zones. (New: weekly anchor, any time of day.)
9. AVP x time - the zone hit at a round half hour: first touch of an AVP zone on the bar that ends at :00 or :30 vs any
   other minute -> fade. Control: the same touches at other minutes. (Is "time + level" stronger than level alone?)
10. TIME-PRICE - prior-day high / low at the open: open within 0.1 x ATR of yesterday's high or low -> fade or break in the
   first 15 min (one variant chosen on 2012-19), out 11:00. Control: opens mid-range.

## AFTER PIVOT (only when the focus rule fires)
1. GOLD - time-series trend: long / short XAUUSD by the sign of its 12-month return, rebalanced monthly, vol-scaled.
   Sister: silver (XAGUSD). Book: corr with RDM / Gotobi.
2. GOLD - London fixes: the move from 30 min before to 30 min after the 10:30 and 15:00 London fixes (fade / follow).
   Sister: silver. Placebo: the same windows at 20 random times.
3. GOLD - session split: hold long Asia (18:00-03:00 NY) vs London vs NY hours, as round 58 did for NQ.
   Sister: silver.
4. USDJPY - Tokyo 09:55 fix on NON-gotobi days (is the fix flow only on gotobi days?). Sister: EURJPY.
5. NQ - turn of the month as its own leg (round 55 TOM was KEEP-less; test 5 calendar windows, fixed). Sister: ES.

## DONE (newest first)
- Round 0 CALIBRATION: battery read RDM as DEAD (T3 wanted 2020-26 t >= 2, RDM has 1.80) -> T3 set to t >= 1.75;
  now RDM = CANDIDATE, candle30 = DEAD. Not counted as a round.

## Known dead ends (do not re-test): see prop/RESULTS.md rounds 45-70 and multi/RESULTS.md
(US-index intraday rules ported to gold / DAX / oil / FX: OOS Sharpe ~0; candle-size rules; fib timing rules; hour-of-day
seasonality at 1 pt cost; Asia hold for prop).
