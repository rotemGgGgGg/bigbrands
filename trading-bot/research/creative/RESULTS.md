# 11 mechanism-first NQ intraday ideas (ideas.py) — 2012-19 choose, 2020-26 check, cost 1.3 bp
None reaches 2012-19 t >= 2. Leads worth a second look:
- Initial-balance breakout (09:30-10:30 range, first break after 10:30, stop IB mid, hold 15:55) on NORMAL-width IB days:
  185/yr, win 42%, RR 1.59, IS +1.8 bp (t 1.36), OOS +4.0 bp (t 1.93), last 2y +1.8 bp, 11/15 years. Narrow-IB days are worse (opposite of the textbook).
- Post-shock day (yesterday's range > 2 ATR): fade the first 30 min, 10:00-12:00: 7.5/yr, win 59%, IS +6.7 bp, OOS +17.8 bp (t 1.5), 11/15 years. Small sample.
- London compression breakout: OOS +7.7 bp (t 1.6) but IS t 0.5, 7/15 years.
Dead: overnight-inventory fade, LETF close, round-number pin, lunch reversal, yen lead, DAX lead, MOC imbalance (costs eat a ~0.3 bp signal).

# THE PLUTO SEQUENCE (invented theory, rules written before the test) — pluto.py
Time in 4s (NY session 06-12 -> 90-min quarters, Q3 -> 22.5-min), price in 4s (yesterday's range halves), three true opens
(00:00 / 07:30 / 09:22), Q2 sweep of Q1, entry 09:45, stop under the manipulation low (min 0.15%), exits 2R / liquidity / 12:00.
18 versions (NQ + S&P): none with 2012-19 t >= 1.2.
- Full sequence NQ: 13/yr, win 30-37%, RR 1.6-2.4, IS +0.07 to +0.20R (t <= 0.8), OOS -0.10 to +0.04R, last 2 years -0.2 to -0.3R.
- Without the micro condition (58/yr): IS ~0R, OOS +0.08-0.09R (t 1.4), 8/15 years.
- S&P: same picture. Verdict: the five-scale alignment does not predict direction.

# THEORY FACTORY (factory.py) — 2.48 million generated time x price theories, three gates + shuffled-day placebo
78 conditions (price vs 9 true opens/mids at 7 times, range quarters, sweeps, flow) x 1-3 combos x 30 entry/exit x 2 orientations.
Gates: 2012-17 t>=3 -> 2018-21 t>=2 same sign -> 2022-26 once.  REAL: 142 survivors; PLACEBO: 2.  139/142 positive in 2022-26.
Almost all survivors are ONE family: "today's early move disagrees with yesterday -> go with today, hold to the close".
Core rule (NQ): at 09:45, if price vs the 09:00 open points the opposite way to yesterday's RTH candle -> trade in today's direction 09:45-15:55.
- 114 trades/yr, win 52.3%, RR 1.25, 2012-17 +10.2 bp (t 3.7), 2018-21 +11.0 (t 2.6), 2022-26 +9.7 (t 1.8), 15/15 years positive.
- Robust to the reference time (00:00 ... 09:20 opens all give +5.6 to +9 bp) -> the 09:00 'true open' is not special.
- + London-mid filter: 53/yr, win 55%, RR 1.32, +15 / +17 / +19 bp, 14/15 years.
- S&P: positive in every period but weak (t 0.5-1.5), 8/15 years -> mostly an NQ effect.
- Risk: no stop, max drawdown ~19% of notional (1 MNQ ~ $9K) — needs a stop/size study before use.

# THEORY FACTORY v2 (factory2.py): 87 signed conditions x 13 regime filters (vol, gap, Monday/Friday, Gotobi, FOMC, month
# start/end, day after shock) — 1.85M theories. REAL 173 survivors vs PLACEBO 4; 147/173 positive in 2022-26.
Same family again (go with today's early direction when it disagrees with yesterday); strongest on high-vol days and the day after a shock.

# REVERSAL-DAY MOMENTUM (rdm.py) — tradeable version
At 09:45: today = sign(price - 09:00 open), yesterday = sign(RTH close - RTH open); disagree -> trade today's way, flat 15:55.
| stop / regime | trades/yr | win | RR | 2012-19 R (t) | 2020-26 R (t) | last 2y R | positive yrs |
| none / all | 113 | 52.3% | 1.22 | +0.06 (4.2) | +0.03 (2.1) | +0.06 | 13/15 |
| 0.75 ATR / all | 113 | 50.9% | 1.24 | +0.10 (3.6) | +0.06 (2.0) | +0.13 | 12/15 |
| 0.5 ATR / high vol | 58 | 48.7% | 1.46 | +0.15 (2.8) | +0.14 (2.5) | +0.27 | 13/15 |
Prop 50K (2020-26 starts): 0.5 ATR / high vol, ~$200-400 risk -> ~42% payout / 58% fail; ~$3K/yr per MNQ unit.
Verdict: first NQ intraday rule that passed every gate; real but thin (~0.1 R/trade) — better as a portfolio sleeve than a prop strategy.

# NQ LAB rounds (nqlab.py + rdm_defs/nqlab2/nqlab3/book.txt)
Tested theories: RDM surface, trapped overnight, two-day trap, exhaustion, weekly drift, early extreme, turnaround Tuesday, small gap fill,
gamma regime afternoon, lunch-range break, closing-extreme gap fade, overnight tug-of-war, FOMC/opex/month-end/start/Gotobi days on NQ.
Only RDM passes. What RDM is:
- needs DISAGREEMENT with yesterday: same-direction days give 0 (control); overnight reversal (vs RTH) gives 0 -> it is yesterday's RTH candle.
- robust to definitions (yesterday RTH/morning/afternoon; today vs 00:00/09:00/09:30): all positive OOS; pays evenly morning and afternoon.
- NQ-specific: S&P weak +, Nikkei IS only, DAX/FX/gold none.  Skip FOMC days (RDM on FOMC 2020-26: -46 bp).
COMBINED BOOK (walk-forward Sharpe weights, 10% vol, 2016-26 out of sample):
- RDM alone: Sharpe 0.89, CAGR 18.9%, maxDD -14.6%
- GOTOBI + RDM: Sharpe 1.71 (t 5.7), CAGR 22.6%, maxDD -18.5%, 10/11 years positive (2024 -3.8%); prop 3% vol 73% payout / 13% fail
- GOTOBI + TSMOM + REVERSAL + TOM + RDM: Sharpe 1.73, CAGR 21.9%, maxDD -16.6%, 10/11 years (2024 -2.3%)
Correlation RDM vs others |r| <= 0.10.

# CREATIVE LAB (crazy_lab.py, tests 27/27) - 12 original time-based theories, one run, a null per theory
PTMAP (price x clock memory map), CLOCKWICK (same-weekday high/low touched at the clock time it was printed), SWEEP
(same-weekday wick cluster swept and reclaimed), SPEED (arrival speed at yesterday's / overnight high-low), ECHO (analog
nights vote), GHOST (toward yesterday's price at the same clock time), MIRROR (move into 03:00 / 09:30 vs out of it),
FIBTIME (Fibonacci minutes after the open), XCLOCK (yesterday's high/low clock time = reversal time), RVOL (volume vs the
same 5 minutes on past days), CALENDAR (turn of month, OPEX, quarter end), DEJAVU (same 09:30 price after the same night).
Choose 2012-19, judge 2020-26, 20 nulls each; alive = IS t >= 2 and OOS t >= 2 and above every null.
Random-walk run (4,042 fake days, 5 nulls): all 12 dead, ~2 minutes.
REAL RUN (4,087 sessions 2011-2026, 20 nulls each, ~7 min): ALL 12 DEAD. In 9 of 12 even the best 2012-19 setting is
negative after cost (nothing to choose). Only SWEEP shows something: 0.1% sweep of a same-weekday wick cluster, reclaimed,
hold to 15:45 -> 2012-19 +1.9 bp t 0.54 (n 588), 2020-26 +15.9 bp t 1.93 (n 234), nulls best t 1.02. IS too weak to
call it - a watch item, not alive.
Edge Lab > Creative Lab (local only; not in the static/published build).

## CREATIVE LAB round 2 (crazy_lab.py --round 2, tests 41/41): 8 questions on the one surviving family
'Today's early move disagrees with yesterday's RTH candle -> go with today': D_CORE (reference / entry / exit), D_AGREE
(control: agree days), D_BIGY (yesterday's size), D_STREAK (2-day streak), D_VOL (calm / wild), D_GAP (overnight agrees),
D_WEEKDAY, D_EXIT (11:00 ... next 09:30). Nulls: yesterday's direction / the label taken from a random day.
The family was found on data up to 2021 -> 2020-26 is not virgin here; the nulls decide. Result: pending.
Round 2 result (user's PC, 20 nulls): all 'dead' by the strict rule (OOS t >= 2 AND above the BEST of 20 nulls), but:
D_CORE 09:45 vs 09:00 open, to 15:45: 2012-19 +8.72 bp t 3.76 (n 997), 2020-26 +7.04 bp t 1.86 (n 882), best null 2.34.
D_AGREE (same trade on AGREE days): +0.37 bp t 0.17 / -3.14 bp t -0.90 -> the disagreement is what carries it.
Big yesterday +16.6 / +11.5 bp; wild regime +11.6 / +9.4 bp (t 1.94); best exit 15:45; no weekday effect.
Next: d_confirm.py - frozen rule, disagree vs agree per year, 1000-shuffle permutation p (calibrated: 40 random walks
-> 7% at p <= 0.05, 0% at p <= 0.01), and the S&P 500 proxy (never used).
d_confirm result (frozen rule): NQ 2011-2026 disagree +7.12 bp/trade (t 3.35, n 1,997, win 52.5%) vs agree -0.94 bp;
disagree > agree 12/16 years; permutation p 0.004. 2011 (before the factory's data) -5.78 bp.
S&P 500 proxy (never used, HistData index, cost 0.5 pt): disagree +1.15 bp (t 0.68) vs agree -1.86; 9/16 years; p 0.061.
Pre-set bar (ES p <= 0.05) missed -> NOT CONFIRMED on a second market. Same sign, about 1/4 the size.
Status: strongest NQ lead of the whole project, on watch (not buried, not alive). Open: real ES futures (paid), paper.
