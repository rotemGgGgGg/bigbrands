# The crowd level (user's dream, 2027-01-02)
One or two levels on NQ a day, from a huge calculation with a simple look. Price comes down to it: long. Comes up to it: short. 1:10 or more.
Idea: keep a virtual crowd with real entry prices and times; find the price where the last weak seller (buyer) has been broken.

## Round C1 - crowd_small.py: does price turn at the crowd level more than at any other line? - written before the run
Data: HistData NSXUSD 1-minute, no volume (activity = candle range). 2025-26 stays LOCKED and is not read by any statistic.
Crowd: every 5 minutes new positions enter, sized by the range. Types: chasers (with the last 15 minutes), faders (against), both.
Each has a stop at a lognormal distance (median 0.3 / 0.6 / 1.0 of the average day range A), memory half-life 1 / 5 / 20 days.
A stop that price has crossed is gone. What is left is the fuel below (sell stops) and above (buy stops) the price.
Level at 09:30, frozen for the day, within 0.1-1.5 A: EDGE = where the fuel falls fastest; Q80 = where 80 % of it is spent.
54 crowds in all. Trade: first touch 09:30-15:30, limit at the level, stop 0.05 A, target 10 / 20 / 30 R, else out 15:55, cost 1 bp,
stop first inside a minute, only the stop counts in the entry minute.
Control: the same distances from the open (in A) dealt to random other days, 200 times.
CHOICE 2015-20 by mean R at 1:10. JUDGE 2021-24. PASS: (a) the best of 54 on 2015-20 beats the 95th pct of the best of 54 in the control;
(b) on 2021-24 its win rate and mean R at 1:10 both beat the control's 95th pct; (c) mean R on 2021-24 > 0 after cost.
### C1 result -> FAIL. Best of 54 on 2015-20 +0.20 R at 1:10, control's best-of-54 95th +0.42. Judge 2021-24: 70 trades, win 10.0 % vs 6.6 %
(95th 11.1 %), +0.13 R vs 95th +0.35. Across all 54 the edge over the control was -0.06 R in 2015-20 and +0.10 R in 2021-24: no steady effect.

## Round C2 / C3 - crowd_live.py: the level moves as people break - written before the run
Same crowd, 54 settings, trade, split and gate as C1. One change, from the idea itself: the two levels are recomputed every 30 minutes
09:30-15:00 and each is valid for the next 30 minutes; one trade a side a day (the first touch). 2025-26 stays locked.
Control: each day's whole path of distances is dealt to another day. C2 = candle range as activity (cloud). C3 = the same on the PC's NQ
futures with REAL volume, one run, same gate. These are the 2nd and 3rd try at this idea: count them when judging.
### C2 result -> FAIL, and a flaw in my design: the moving level runs away from price (about 10 trades in 6 years for the "best"), no minimum
number of trades was set. Edge over the control across all 54: -0.01 R (2015-20).
Rule added before the next run, from the user's own spec: only settings with >= 2 trades a week on 2015-20 (600 trades) may be chosen, the
control's best-of is taken over the same settings. Both versions (frozen 09:30 / moving) run together from here on.
### C2 result with the two-a-week rule -> FAIL (both versions, all three gates)
Frozen: judge 2021-24 win 6.0 % vs 6.1 % on random lines, -0.16 R. Moving: 480 trades, win 7.5 % vs 6.7 % (95th 8.6 %), -0.08 R vs -0.18 R.
The moving version leans the same way in both periods (+0.12 / +0.11 R over the control) but inside the noise and below zero after cost.
The two settings that qualify are near copies, so this is one hint, not two. Random lines win 6-7 % at 1:10 here, not 9 %: the day often ends first.
Next: C3 on the PC with real volume, same rules. If it fails too, the hand-made crowd is dead and only the fitted crowd is left to argue for.
### C3 result (user's PC, NQ futures with real volume, 2027-01-02) -> FAIL, both versions, all gates. The hand-made crowd is DEAD.
Frozen: judge 2021-24 538 trades, win 4.8 % vs 6.5 % on random lines, -0.36 R vs -0.18 R (worse than chance).
Moving: 544 trades, win 7.7 % vs 6.8 % (95th 8.5 %), -0.11 R vs -0.17 R. The hint of C2 (+0.12 / +0.11 R) is gone with real volume:
-0.03 R in 2015-20, +0.03 R in 2021-24. 2025-26 was never opened.

# The world level (new story, user go-ahead 2027-01-02)
NQ's price does not say what NQ is worth; the other markets do. Two lines: where NQ is too cheap / too dear against all of them together.
## Round W1 - world_level.py - written before the run
Data: HistData 1-minute 2015-24 (2025-26 locked): NQ, S&P, DAX, USDJPY, EURUSD, gold, WTI oil, on one New York clock.
Fair value = NQ at the anchor x exp(sum of beta x each market's move since the anchor). Betas: ridge on 5-minute returns of the previous
20 days only. Gap e = log NQ - log fair. Lines at -k and +k times the usual size of e at that minute (previous 20 days), from the last closed minute.
Grid, 16: anchor yesterday 16:00 / today 09:30; k 1, 1.5, 2, 2.5; basket = S&P alone / all six.
Trade: 09:45-15:30, price comes from above to the lower line -> long at the line, mirror short; one a side a day; stop 0.05 A, target 10 / 20 / 30 R,
else out 15:55; cost 1 bp; stop first. Only settings with >= 600 trades in 2015-20 may be chosen.
Control, 200 times: each trade moved to a random other day of the same period, same minute and side, price having moved the same way in the last 15 minutes.
CHOICE 2015-20 by mean R at 1:10; JUDGE 2021-24. PASS: (a) best on 2015-20 above the 95th pct of the control's best-of-grid; (b) judge win rate and mean
R above the control's 95th; (c) judge mean R > 0; (d) still > 0 when the fill is one minute late.
Reported only: wider stops, the drift after 30 / 60 minutes.
### W1 result -> FAIL, all four gates. DEAD as a 1:10 level.
Chosen: all six, anchor yesterday 16:00, k 1.5. 2015-20: 655 trades, -0.02 R (best-of-grid control 95th +0.10). Judge 2021-24: 397 trades
(99 a year), win 7.6 % vs 8.2 % in the control (95th 10.8 %), -0.08 R vs -0.07 R; one minute late -0.03 R. Wider stops: inside the control too.
Drift after 60 minutes: +0.01 A over the control, nothing. Betas 2021-24: S&P 1.22, the other five between -0.10 and +0.02: once the S&P is in,
the other markets say almost nothing about NQ, so "the whole world" was really S&P alone.
Limits: WTI 2024 missing (HistData), CFD prices, control matched on minute, side and the direction of the last 15 minutes. 2025-26 never opened.
