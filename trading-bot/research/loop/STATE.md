# Loop state

Rounds done: 10 (focus block to round 15) | variants tested: 45 | DEAD 10 | LEAD 0 | CANDIDATE 0
Best so far: -

## /rotem - 10 סיבובים (08.12.2026)
נבדק: 10 רעיונות זמן x מחיר / AVP / זרימה, NQ (אחות ES), 2012-26, עלות 1 נק', הגרסה שנבחרה על 2012-19.
| גרסה | אחוז הצלחה | ממוצע לעסקה + $ ל-MNQ | סיכון : סיכוי | טוב / לא טוב |
|---|---|---|---|---|
| 1 כלל 80 % (VA) | 45% | +3.4 bp, +$4.9 | 1 : 1.32 | לא טוב (t 1.03) |
| 2 פריצת IB | 51% | +0.2 bp, +$1.0 | 1 : 0.99 | לא טוב (t 0.10) |
| 3 POC עירום | 46% | -1.8 bp, -$3.6 | 1 : 1.09 | לא טוב |
| 4 פייד קיצון לילה | 35% | -2.0 bp, -$1.8 | 1 : 1.78 | לא טוב (t -2.64) |
| 5 מתיחת VWAP 15:00 | 41% | -2.9 bp, -$1.1 | 1 : 1.38 | לא טוב |
| 6 פריצת איזון | 44% | -0.5 bp, +$0.9 | 1 : 1.30 | לא טוב |
| 7 AVP קבלה | 56% | +2.6 bp, +$9.6 | 1 : 1.08 | לא טוב (t 1.26, ES הפוך) |
| 8 AVP שבועי | 40% | -2.1 bp, -$2.5 | 1 : 1.40 | לא טוב |
| 9 AVP x שעה עגולה | 40% | -2.1 bp, -$6.5 | 1 : 1.14 | לא טוב |
| 10 זרימת ETF ממונף | 44% | +0.4 bp, -$2.0 | 1 : 1.16 | לא טוב (t 0.25) |
שורה תחתונה: 10/10 DEAD, 0 LEAD, 0 CANDIDATE - שום רעיון זמן x מחיר או AVP לא מתקרב לרף של RDM.
($ ל-MNQ = ממוצע הנקודות x 2; הסימן יכול להיות שונה מה-bp כי השנים האחרונות במחיר גבוה יותר.)

## FOCUS (user, 08.12.2026): TIME x PRICE and AVP first. PIVOT RULE: after the CREATIVE block (up to round 15) with no LEAD or CANDIDATE,
## move to the "AFTER PIVOT" ideas. Market NQ, sister ES, unless the idea says otherwise. Data from 2011 (choose 2012-19).
## Known AVP history (prop/RESULTS.md rounds 31-38, 53): zones matter since 2023 (beat moved zones 20/20) but 2011-22
## is negative -> under T3 (2012-19 must be positive) an AVP rule needs something NEW, not the same pierce trade again.

## QUEUE (top = next)
11. CREATIVE - the loop's own losers, both markets: round 4 (fading the overnight extreme in the first hour) lost on NQ
   (t -2.64) AND on ES (t -4.38). Test the mirror ONCE, written before: when RTH trades through the overnight high / low
   in 09:30-10:30, go WITH the break, stop at the overnight midpoint, out 12:00. Honest flag in RESULTS: idea came from a
   failed test; it still has to pass all seven checks, sister included.
12. CREATIVE - "the high is in": the RTH high (or low) printed in 09:30-10:30 and NOT exceeded for 90 minutes -> trade
   against it from that moment to 15:55, stop 1 tick beyond that extreme. Time decides when a level becomes the day's
   extreme. Control: extremes that were exceeded within 90 minutes, same entry minute.
13. CREATIVE - volume footprint: the first RTH minute after 10:00 with volume > 5 x the 20-day average of THAT minute of
   the day (not at a scheduled news minute) -> go with its direction for 30 / 60 min (one chosen on 2012-19). Big
   size arriving at an odd time = someone informed. Control: 5 x minutes at news times (08:30 / 10:00 / 14:00 FOMC).
14. CREATIVE - cross-market levels: build the AVP ladder from ES and trade its first touch on NQ (ES-level touch fade,
   0.4 S, 1.5 x). If the zones are real watched levels, the index-wide ones (ES) should matter for NQ too. Control:
   ES zones moved 0.5 S. (Needs only NQ + ES.)
15. CREATIVE - selection as the strategy: each January, pick the 30-min RTH window (and side) with the best t over the
   PREVIOUS 3 years, trade only that window all year. The rule is the selection, so every year is out of sample by
   construction. Control: a random window each year. (Does "what worked lately" keep working one more year?)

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
- Round 10 leveraged-ETF close flow, no stop (NQ / ES): DEAD. k 1.5 chosen (2012-19 t +1.15); 2012-26 +0.4 bp, t 0.25;
  2020-26 -1.8 bp. With quant_loop iter 9 + prop round 41 the family is closed.
- Round 9 AVP touch on a :00 / :30 bar, fade (NQ / ES): DEAD. Best of 8 on 2012-19 t +0.27; 2012-26 -2.1 bp, t -2.12;
  2020-26 t -2.83; other minutes lose the same.
- Round 8 weekly AVP fade Mon-Wed (NQ / ES): DEAD. 2012-26 -2.1 bp, t -2.33 (2012-19 -4.1 bp, t -3.91); moved zones
  lose about the same (-3.2 bp); ES -0.8 bp.
- Round 7 AVP acceptance (NQ / ES): DEAD. 7 of 8 variants negative on 2012-19; the one positive (L1-3, 3 closes,
  stop 1 S) 2012-26 +2.6 bp, t 1.26; 2020-26 t 1.32; ES -3.0 bp (opposite sign).
- Round 6 balance break / time at price (NQ / ES): DEAD. 2012-26 -0.5 bp, t -0.69 (2012-19 -2.5 bp, t -2.97);
  reversed side loses too; the 0.3 x box fires about 9 days in 10.
- Round 5 15:00 VWAP stretch (NQ / ES): DEAD. k 1 / 1.5 / 2 all negative on 2012-19 (k 1: -3.6 bp, t -4.17);
  k 2 on 2012-26 -2.9 bp, t -1.24; the 13:00 control loses the same.
- Round 4 overnight extreme fade (NQ / ES): DEAD. 2012-26 -2.0 bp, t -2.64, win 35 %; ES -3.2 bp, t -4.38;
  4/15 years up.
- Round 3 naked POC magnet (NQ / ES): DEAD. k = 1 / 2 / 3 days back all negative on 2012-19 (-2.0 / -4.5 / -7.2 bp);
  k = 1 on 2012-26 -1.8 bp, t -1.13; touched POCs the same (-1.7 bp).
- Round 2 Initial Balance break (NQ / ES): DEAD. All 9 variants negative on 2012-19 (about -0.9 bp on 1,800 trades);
  the least bad (break 12-14, 1.5 x IB) 2012-26 +0.2 bp, t 0.10.
- Round 1 Market Profile 80 % rule (NQ / ES): DEAD. Best of 8 on 2012-19 = VA 70 %, 2 closes inside, hold to 15:55;
  2012-26 +3.4 bp, t 1.03, 2020-26 t 0.38, ES t 0.34. Far-edge target versions negative.
- Round 0 CALIBRATION: battery read RDM as DEAD (T3 wanted 2020-26 t >= 2, RDM has 1.80) -> T3 set to t >= 1.75;
  now RDM = CANDIDATE, candle30 = DEAD. Not counted as a round.

## Known dead ends (do not re-test): see prop/RESULTS.md rounds 45-70 and multi/RESULTS.md
(US-index intraday rules ported to gold / DAX / oil / FX: OOS Sharpe ~0; candle-size rules; fib timing rules; hour-of-day
seasonality at 1 pt cost; Asia hold for prop).
