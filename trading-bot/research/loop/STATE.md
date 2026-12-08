# Loop state

Rounds done: 0 | variants tested: 0 | DEAD 0 | LEAD 0 | CANDIDATE 0
Best so far: -

## QUEUE (top = next)
0. CALIBRATION (do first): run RDM (prop/algo_checks.rdm_series logic, sister = ES) and one known-dead rule (candle30)
   through loop/battery.py. RDM must come out CANDIDATE and candle30 DEAD - if not, fix the battery before round 1.
1. GOLD - time-series trend: long / short XAUUSD by the sign of its 12-month return, rebalanced monthly, vol-scaled.
   Sister: silver (XAGUSD). Book: corr with RDM / Gotobi.
2. GOLD - London fixes: the move from 30 min before to 30 min after the 10:30 and 15:00 London fixes (fade / follow).
   Sister: silver. Placebo: the same windows at 20 random times.
3. GOLD - session split: hold long Asia (18:00-03:00 NY) vs London vs NY hours, as round 58 did for NQ.
   Sister: silver.
4. USDJPY - Tokyo 09:55 fix on NON-gotobi days (is the fix flow only on gotobi days?). Sister: EURJPY.
5. NQ - turn of the month as its own leg (round 55 TOM was KEEP-less; test 5 calendar windows, fixed). Sister: ES.

## DONE (newest first)
-

## Known dead ends (do not re-test): see prop/RESULTS.md rounds 45-70 and multi/RESULTS.md
(US-index intraday rules ported to gold / DAX / oil / FX: OOS Sharpe ~0; candle-size rules; fib timing rules; hour-of-day
seasonality at 1 pt cost; Asia hold for prop).
