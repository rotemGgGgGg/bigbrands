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

# The S-T-P-M theory (the user's own, 2027-01-02): S stupid money (everyone trading ICT), T time, P price -> M, the secret entry (still open)
## Round S1 - stm_engine.py: does the state of S say when the day's high / low is in? - written before the run
S engine: 47 ICT triggers (FVG edge / middle, inverse FVG, order block, MSS, OTE 62 / 70.5 / 79 on 1-5-15 min; sweeps of yesterday, overnight, Asia,
London, last hour; ORB 5-15-30-60 break / retest) x 3 stops x 3 targets (1-2-3 R) x 3 biases x 5 time windows = 6,345 traders, each at most 3 trades a day.
Every minute: how many are in, under water, just broken, just entered, how long stuck, how many stops sit just beyond price.
Moments: new RTH low (high) 09:45-15:00, first per 5 minutes. Question: is it the day's extreme (not passed by more than 0.05 A until 16:00)?
Three models, same learner: T+P (clock, depth, speed) | T+P+S | T+P+R, R = the same traders entering 10-90 random minutes later.
Data HistData NQ; learn 2015-19, 2020 sets the threshold, JUDGE 2021-24; 2025-26 locked and not read.
PASS: (a) AUC of T+P+S above T+P, 95 % day-bootstrap interval above 0; (b) the same against T+P+R (so it is ICT, not any crowd).
Reported only: S's own win rate and R per family; the 1:10 trade (next open, stop 0.05 A) on the top 5 % of moments.
"HUGE OR DEAD", the user's bar for the whole theory, locked before any result: the final M must win >= 20 % at 1:10 (or the same money at 1:20 / 1:30),
at least 2 trades a week, on years it never saw, after cost, and above the 95th pct of its control. Anything less is DEAD; "almost" does not count.
S1 is only the first brick: failing (a) means S as built here tells nothing about the turn.
(First start crashed on a type error before any number was printed; nothing in the rules changed.)
### S1 result -> FAIL, both gates. 16.9 million S trades; 10,326 judged moments 2021-24, 16.2 % of them real turns.
S really is stupid: 37.1 % wins, -0.15 R a trade after cost, every family loses (ORB least, -0.04; order block most, -0.21). But the same traders
entering at random minutes lose the same (-0.14 R): ICT itself adds nothing, for them or against them.
AUC T+P 0.611 | T+P+S 0.610 | T+P+random 0.601 | S alone 0.582. (a) -0.001 [-0.011, +0.009], (b) +0.009 [-0.004, +0.020].
Knowing who is in, stuck or broken adds nothing to clock and price, because S is itself computed from price. Top 5 % of T+P moments: 29.5 % real turns
against 16.2 %, 1:10 win 5.3 %, +0.17 R (437 overlapping trades) - far below the locked bar (20 %), not a strategy.
This closes S as a state counted from NQ's 1-minute chart. It does not test S seen in real orders (MNQ ticks by trade size, 256 days, PC only).

## Round S2 - tick_s.py: S from real orders (MNQ ticks with bid / ask, PC only) - written before the run
Honest limit first: the tick year is 16 Dec 2025 - 11 Dec 2026, INSIDE the locked years. So 2026 is opened here, for order-size questions only.
Jan 2025 - mid Dec 2025 stays locked. One year cannot prove 1:10; this is a sign-of-life test.
Orders: prints with the same time stamp and the same side are one order. SMALL = 1-2 contracts, MID 3-9, BIG 10+. Side from bid / ask.
First, is the small trader stupid? Result of small and big orders 5, 30 minutes later and at 16:00, in points before cost.
Then the S1 question (new RTH low / high 09:45-15:00: is it the day's extreme within 0.05 A?), five measures of the trapped side, mirrored for highs:
 PANIC small selling in the last 5 minutes against normal for that time | DIP small buying minus selling in the last 15 minutes |
 TRAPPED the same since 09:30 | PAIN how far under water the small buyers of today are | GONE small volume of the last 3 minutes against its peak in 30.
Each is cleaned of clock, depth, range and speed. CHOICE: the strongest on the first half of the days. JUDGE: the second half, same sign.
PASS: (a) p < 0.05 one-sided, clustered by day; (b) |z| larger than the same measure made from BIG orders; (c) still p < 0.05 after removing the
same measure made from ALL volume. Reported only: 1:10 trade on the top 10 % of judged moments, all five measures on both halves.
### S2 result (user's PC, 2027-01-02) -> FAIL. 246 days 2025-12-16 .. 2026-12-11, 551 million trades, 2,616 moments (1,238 judged), 16.9 % real turns.
Small orders: 73 % of orders, 35 % of volume. They lose 0.10 points a contract after 5 minutes, mid 0.09, big 0.21: about the half spread everyone
pays, so the small trader is not measurably more stupid than the big one.
Chosen PANIC, but with the opposite sign (LESS panic = real turn): 1st half z -3.37, 2nd half -1.07 (p 0.141) FAIL; (c) p 0.133 FAIL. (b) "passes" by
1.07 against 1.06, which means nothing: big orders show the same. Top 10 % of judged moments: real turn 24.1 % vs 17.8 %, 1:10 win 3.5 % vs 7.0 %.
Against the locked bar (20 % at 1:10): DEAD. S has now failed both as a population on the chart (S1) and as real small orders (S2).
16 Dec 2025 - 11 Dec 2026 is now spent for order-size questions; Jan - mid Dec 2025 is still locked.

## PARKED IDEA - M with the move (2027-01-02; the user finds it interesting and is developing the theory himself: do not test before the user says so)
S breaks and price does not turn: it keeps running, because they are forced out. Enter WITH the move after S has broken, small stop, 1:10 or more.
Hints only: Noise Band (enters with the move) passed nearly all its tests; ORB lost least of all ICT families in S1 (-0.04 R).
Against it: it breaks the user's rule "down to the level = long", and the 20 % at 1:10 bar stays.

## Round S3 - broken.py: the broken MAN, not the broken stop (the user's definition, 2027-01-02) - written before the run
"Broken" = an ICT trader who lost his discipline: he has lost, is sure that here is the bottom, and enters again to burn another account.
Strategies, 940: the 47 ICT entries of S1 x 5 confluences (none | inside a 15 / 60 minute FVG | SMT against the S&P | both | after a liquidity grab)
x 4 time windows, stop behind the structure, target 2R. Each has 4 people: he breaks after 2 or 3 losses in a row on one side; then he enters at the
market 3 minutes after each loss with no setup, same risk, until a win calms him or 2 or 3 more losses finish the account. 3,760 people.
After a loss he enters the SAME way (the user's experience) or FLIPS (tested too).
T: accounts finished on one side in the last 5 or 15 minutes reach the 50th or 80th percentile of the daily peaks of the previous 60 days;
first time a day a side, 09:45-15:00. P = the next minute's open. M: AGAINST the move (the longs are finished: buy) or WITH it (sell).
Stop 0.05 or 0.10 A, 1:10, out 15:55, 1 bp. Grid: same / flip x 2 windows x 2 levels x 2 directions x 2 stops = 32.
Control, 200 times: another day of the same period, same minute, among the 40 with the most similar move over the last 60 minutes.
Data HistData NQ + S&P, CHOICE 2015-20 (>= 300 trades), JUDGE 2021-24, 2025-26 not read.
PASS: (a) best on 2015-20 above the 95th pct of the control's best of 32; (b) judge win rate and mean R above the control's 95th; (c) mean R > 0;
(d) > 0 one minute late. HUGE OR DEAD as locked: 20 % at 1:10 and 2 trades a week. Reported: 1:20, 1:30, and random-minute people instead of ICT.
### S3 result -> FAIL, all four gates.
3,760 people, 17.2 million calm trades; they broke 1.19 million times, made 2.13 million revenge trades, 0.39 million accounts finished.
Revenge trades win 33.1 % at 1:2, calm ones 31.3 %: the broken man does not pick worse moments, he only trades more.
Chosen on 2015-20: same way, 15 minutes, 80th percentile, WITH the move, stop 0.05 A: +0.14 R (control's best of 32, 95th +0.28). Judge 2021-24:
358 trades (1.7 a week), 1:10 win 4.2 % vs 6.7 %, -0.36 R vs +0.01 R; 1:20 0.6 %, 1:30 0. Of the 32 versions none is above 6.7 % at 1:10 on 2021-24;
AGAINST and WITH change places between the two periods, which is what noise does. People with random entries look no worse than ICT people.
So the parked idea (M with the move after S breaks) was tested here in this form and fails too. DEAD by the locked bar.
S computed from the chart is now closed in three forms (C1-C3 crowd, S1 population, S3 broken man) and once from real orders (S2).
Not tested: S measured directly (real retail positioning on the Nasdaq from brokers), if such history can be had at all.

## Round S4 - grades.py: is an A+ setup better than a C setup? - written before the run
The user's old question: "if A+ exists, why not trade only A+?". Every ICT entry of S1 (47 kinds, 09:30-15:30) gets a grade from what is visible
that minute, never afterwards. Eight ingredients: inside a 15 / 60 minute FVG | SMT against the S&P | liquidity just taken | discount / premium |
kill zone (09:30-11:00, 13:30-15:00) | yesterday's direction | displacement in the last 15 minutes | another kind of entry on the same side.
Simple grade = how many are there. CLEAR = that count minus the count for the other side ("it is obvious" in real time).
1,000 mentors: each picks 3-6 ingredients with his own weights, half of them also look at the other side. A+ = his top 5 %, C = his lower half
(both lines set on 2015-20). Result = R before cost at 1:2 with the structure stop, and the 1:10 win rate with a 0.05 A stop; each family weighs the same.
Three answers are allowed: better, same, worse. REAL only if A+ minus C has the same sign in 2015-20 and 2021-24 with both 95 % day-bootstrap
intervals off zero. Mentors: how many have A+ above C, and how the best mentor of 2015-20 did in 2021-24. 2025-26 not read.
### S4 first look: no real difference at 1:2. At 1:10 the simple A+ came out BETTER (+1.2 and +4.4 points). Before believing it, one follow-up,
written after seeing that number (so it can only kill it, not prove it): A+ against the same kinds of entry in the same 15 minutes, and against the
OPPOSITE trade at the same moment and price. If the time of day or plain movement explains it, both gaps close. Mean R at 1:10 after cost is shown.
### S4 result -> THE SAME. A+ is not better than C. 0.65 million ICT entries, 2,054 days.
At 1:2: A+ minus C -0.06 R in 2015-20, +0.05 R in 2021-24, sign flips. Every grade wins 29-32 %. No ingredient (FVG, SMT, liquidity, discount, kill zone,
bias, displacement, second entry) helps in both periods.
1,000 mentors: A+ beats C for 18 % of them in 2015-20 and 63 % in 2021-24; the two periods agree with correlation -0.02. The ten best of 2015-20:
+0.060 R then, +0.006 R after. Their A+ lost 0.11 R a trade after 1 bp.
1:10: the first look said BETTER in both periods; entering at the close of the same minute it is WORSE than the same family in the same 15 minutes in
2015-20 (-0.17 R) and +0.10 R [-0.04, +0.24] in 2021-24. The sign flips against the opposite trade too (-0.23 R, then +0.15 R). Both sides lose after cost.
So neither "A+ works" nor "fade A+" is there. A+ at 1:10 won 4.6 % and 6.9 %, far from the locked 20 %.

## Round S5 - unbearable.py: M is what S cannot do - written before the run
The user: the ICT edge is the man, not the model. So maybe M is where people cannot go. He chose all three: (1) go on after a run of losses,
(2) hold the winner, (3) do nothing for days. Is anyone paid for them?
Entries, 50, first one of the day 09:35-15:00: the 47 ICT entries and three with-the-move ones (price leaves the day's usual move x 1, 1.5, 2).
Stops 0.05 / 0.10 / 0.20 A, 1 bp. Exits 1, 2, 3, 5, 10, 20 R or hold to 15:55. Data HistData NQ, 2015-20 and 2021-24; 2025-26 not read.
HOLD: hold to 15:55 minus exit at 2R. STREAK: trades after >= 5 losses in a row (1:10) minus the others. WAIT: trades after >= 3 days without an entry
minus the others. Each pooled over all entries; REAL only if both periods have the same sign with 95 % day-bootstrap intervals off zero.
M: 50 entries x 3 stops x 4 filters (all | after 5 losses | after 3 quiet days | both) x exit 1:10 or hold; CHOICE 2015-20, >= 150 trades; JUDGE 2021-24.
Control, 200 times: the same trades with coin-flip sides. PASS: (a) best on 2015-20 above the 95th pct of the control's best; (b) judge mean R above
its control's 95th; (c) > 0 after cost. HUGE OR DEAD stays: 20 % at 1:10 and 2 trades a week.
### S5 result -> M as defined FAILS (best of 554 +0.53 R in 2015-20 vs coin's best +0.72; judge +0.21 R vs 95th +0.28). STREAK and WAIT: not real.
HOLD is REAL in both periods at stops 0.05 and 0.10 A (all entries +0.11 / +0.15 R and +0.06 / +0.11 R over taking 2R): the first thing in C1-S5 that lives.
It pays only WITH the move; ICT entries held to the close make about nothing (-0.05 .. +0.05 R).
Follow-up, written after seeing it, built to break it (unbearable_check.py). Leaves the day's usual move x1, stop 0.10 A, hold to 15:55:
2015-20 +0.21 R [+0.05, +0.38], 4.0 trades a week, wins 22 % of 4.8 R; 2021-24 +0.35 R [+0.14, +0.56], 3.6 a week, wins 25 % of 4.6 R. Every year
2015-24 positive, 3 bp +0.06 / +0.23, a minute late +0.19 / +0.39, without the 10 best +0.09 / +0.17, longest losing run 21 and 15. x1.5 and x2 agree.
Honest limits: this is the Noise Band family the project already has, not a new secret; the stop size was looked at after the fact; it is an entry with
the move, not a level; 1:10 is reached in 3-4 % of trades (8-10 % at the 0.05 A stop), so the locked 20 % at 1:10 is NOT met. 2025-26 is no clean exam
for it: the Noise Band was already judged on those years in round 76.

## Round S6 - fuel.py: S as fuel - does the move run farther when the stupid money is stuck against it? - written before the run
Trade, frozen from S5: first close each 5 minutes 09:45-15:00 outside the day's usual move (x1), with it, stop 0.10 A, hold to 15:55, 1 bp.
S: the 6,345 ICT traders of S1, the side AGAINST the move, at the entry minute: TRAPPED (under water now) | STUBBORN (entered against it in the last
60 minutes) | BURNED (stopped in the last 60) | FUEL (their stops within 0.3 A ahead) | LEAN (share of all open S that is against it).
Each cleaned of clock, size of the move, range so far and speed. The theory says plus: more S against it, a longer run.
CHOICE: strongest |z| on 2015-20; JUDGE 2021-24. PASS: (a) same sign, one-sided p < 0.05; (b) larger than the same measure from traders at random
minutes; (c) the top third earns more R than the bottom third in both periods. Reported: 1:10 rate by thirds, x1.5 and x2. 2025-26 not read.
If it fails S leaves the equation for good.
### S6 result -> FAIL. S is not fuel: more S against the move never meant a longer run. Chosen FUEL with the opposite sign, judge p 0.080, random
traders stronger (3.03 vs 1.40). (A tie-breaking bug in the ranks was fixed between two runs, rules unchanged; the verdict was FAIL both times.)
By the rule written before, S as stuck fuel leaves the equation.
What the table showed after the fact: STUBBORN and BURNED are negative in both periods at x1, x1.5 and x2: the move runs farther when almost
nobody tried to stop it in the last hour.
## Round S7 - the clean road, one try on fresh data - written before the run
One measure (STUBBORN, the last 60 minutes), one trade (x1, stop 0.10 A, hold). Exams never used in C1-S6: Nasdaq 2011-2014, and the S&P 2015-24.
PASS only if BOTH: fewer S = longer run, one-sided p < 0.05 after clock and price, and the few third above the many third (each market's own thirds).
If not, it was noise and it is closed.
### S7 result -> FAIL on both. Nasdaq 2011-14: few S -0.05 R, middle +0.49, many -0.22, z 1.45, p 0.073. S&P 2015-24: +0.21 / +0.03 / +0.04, z 1.12, p 0.131.
Same direction as the hint but not proven, and the one try is used. Closed.
The S5 trade itself is weaker outside NQ 2015-24: +0.07 R on Nasdaq 2011-14, +0.09 R on the S&P, with the same frozen settings.
Where the theory stands: S is out (reversal, real orders, broken man, grades, fuel). What is left is HOLD, with the move, which is the known Noise
Band family (Zarattini, Aziz and Barbon 2024), not something nobody has.

## Round S8 - verdict.py: one line, two endings (M = P x T) - written before the run
P: the edge of the day's usual move (mean distance from the 09:30 open at this minute, last 14 days, x1 or x1.5). BREAK: the first 5-minute close
beyond it, 09:45-14:30. T decides the side. Four endings, each enters at the 5-minute close that proves it (up to 15:00):
 1 STUCK: 20 minutes later still outside, but no more than 0.03 A beyond the break candle -> against | 2 QUICK: a close back inside within 10 minutes ->
 against | 3 TWICE: back inside, a second trip beyond the line within 90 minutes that makes no new extreme, then a close inside -> against |
 4 HOLDS: all closes of the next 20 minutes outside and more than 0.03 A of progress -> with the move.
Stop: behind the failed extreme (for 4: behind the line) + 0.01 A, at least 0.03 A; or 0.10 A. Exit 1:10 or 15:55. 1 bp. 2 x 2 x 2 = 8 versions an ending.
Control, 200 times: another day of the same period, same minute, side and stop, among the 40 with the most similar last 60 minutes.
Judged apart: AGAINST (24 versions) and WITH (8). CHOICE 2015-20, >= 200 trades; JUDGE 2021-24. PASS: (a) best above the 95th pct of the control's best;
(b) judge mean R above its control's 95th; (c) > 0. HUGE OR DEAD: 20 % at 1:10, 2 a week. 2025-26 not read.
### S8 result -> AGAINST fails all three gates; WITH fails (a) and (b), stays positive.
AGAINST: chosen TWICE x1.5, +0.06 R in 2015-20 (control's best 95th +0.18), judge -0.17 R. STUCK is too rare (0.2 a week). QUICK x1 was -0.10 .. -0.15 R
in 2015-20 and +0.19 .. +0.31 R in 2021-24: the sign flips, so it could not have been chosen.
WITH: chosen HOLDS x1.5, +0.39 R (95th +0.52), judge +0.36 R, 1.2 a week, wins 26 %, but other days with a similar last hour make +0.26 R (95th +0.58):
it is plain momentum; waiting 20 minutes for proof adds nothing measurable over entering at once (S5: +0.21 / +0.35 R).
1:10 is reached in 1-6 % of trades in every version. The locked 20 % is not near. T as "how long it holds beyond the line" does not decide the side.

## Round S9 - cot_s.py: S from the government report - written before the run
Data: CFTC legacy futures-only, "NASDAQ-100 Consolidated" (mini + micro), weekly, Tuesday positions published on Friday. S = non-reportable (small)
traders. LEAN = (long - short) / (long + short); CHANGE = its change in a week. Both as a rank in their own last 52 weeks. Used only from the Monday
after publication; weeks with late reports (Oct 2013, Dec 2018 - Mar 2019, Feb - Mar 2023) are left out.
Prices: HistData NSXUSD 2010-11 .. 2024; 2025-26 not read.
A. Next week, Monday 09:30 to Friday 16:00: weeks with the rank in the top fifth minus the bottom fifth.
B. The S5 hold trade (x1, stop 0.10 A, 1 bp): rank of S turned AGAINST the trade's side; top fifth minus bottom fifth, in R.
Four tests. CHOICE: for A and for B the measure and the sign with the larger |t| in 2011-18. JUDGE 2019-24. Control: the S series shifted in time,
every shift of 26 weeks or more. PASS: same sign and beyond the control's 95th percentile.
### S9 result -> FAIL, both. 865 weekly reports; small traders hold 13 % of the open positions.
Next week: chosen CHANGE (+), 2011-18 gap +0.44 % (t 1.30), judge -0.63 % (t -1.12 against us), p 0.855. Hold trade: chosen CHANGE (-), judge gap has
the wrong sign, p 0.855. LEAN flips or is zero as well. Real small traders, seen weekly, say nothing about the next week or about how far the move runs.
Not tested: positions by price, intraday (OANDA position book), and daily retail flow in QQQ (Nasdaq RTAT, needs a key).

## Round S10 - rtat_s.py: daily retail flow (Nasdaq RTAT, bought by the user) - written before the run
The subscription returns 2026 only, so there is no choose/judge split and a hit is a HINT, never a PASS. At the user's request 2026 is used for S
questions only. The level and the average of the hold trade in 2026 are NOT printed, only correlations, so its locked exam stays closed.
S of day d-1 (published before the 09:30 open of day d): SENTIMENT (net retail buying, last 10 days) and its one-day CHANGE, for QQQ, LEV = TQQQ minus
SQQQ, BIG7 = mean of AAPL MSFT NVDA AMZN META GOOGL TSLA; and ACTIVITY of QQQ + TQQQ + SQQQ. 7 measures.
Targets: A. NQ move 09:30-16:00 of day d. B. R of the S5 hold trade against S turned to the trade's side (ACTIVITY: not turned). Rank correlation.
Control: S shifted in time by 15 days or more, the largest |correlation| of all 14 tests. HINT: beyond its 95th percentile and the same sign in
both halves of the year. Description only: what retail did on the same day when NQ rose or fell.
### S10 result -> S tells nothing about the next day's direction; one HINT (ACTIVITY).
197 days of 2026. Retail trades AGAINST the day's move: the change of TQQQ-minus-SQQQ buying correlates -0.55 with NQ the same day. Nothing known before
the open predicts the day's move (largest 0.13). HINT: after days of high retail ACTIVITY the hold trade pays more (+0.25, bar 0.24, both halves).

## Round S11 - crowd_noise.py: the hint on 14 years - written before the run
Stand-in for ACTIVITY: dollars traded in TQQQ + SQQQ (Yahoo, free), rank correlation with ACTIVITY in 2026 +0.77 (QQQ's range: +0.60).
LOUD = that, yesterday, / its mean of the 60 days before. One measure, one sign (+), nothing chosen. Hold trade as in S5, 2011-24, 2025-26 not read.
PASS, all: (a) top fifth of LOUD minus bottom fifth > 0 in each of 2011-14, 2015-20, 2021-24; (b) rank correlation 2011-24 above the 95th pct of
LOUD shifted in time by 60 days or more; (c) the same after removing yesterday's QQQ range / its 60-day mean and NQ's 14-day range from both sides
(ranks) - otherwise it is volatility, not S. Also shown: the hold trade only after the loudest third of days.
### S11 result -> FAIL, and the S10 hint is WITHDRAWN: it was a measuring error of ours.
(a) fails: loudest minus quietest +0.42 / -0.56 / -0.22 R. (b) "passed" only because a losing trade costs -1 R minus the spread, and the spread in R is
smaller when the market is wide, so the RANKS of the losers simply follow volatility (14-day range +0.61 with the result). Before cost there is nothing:
S11 -0.04 (p 0.99), S10 ACTIVITY +0.01 instead of +0.25, largest of all 14 tests 0.13 (p 0.80).
What is left of S: in 2026 retail traded against the day's move (-0.55), which describes them but predicts nothing. S leaves the equation.
Lock: 2026-01 .. 2026-11 was read for S correlations only; the hold trade's level in 2025-26 was not looked at.

## Round S12 - real_people.py: real people at the moment they break - written before any result was seen
Data: Hyperliquid, where every fill is public with its wallet. People = wallets seen trading the Nasdaq-100 or S&P 500 perpetual (xyz:XYZ100, xyz:SP500)
in a 25-minute stream on 2 Jan 2027, their own fill history from Oct 2025 (the API keeps the last 10,000 fills). Wallets are not stored in the repo.
Bots out: 2,000 fills in two days, more than 30 trades on an average active day, or under 20 % of fills taking liquidity. These are crypto-exchange
traders, not ICT traders by proof. A trade = from flat to flat.
BROKEN entry: opened within 15 minutes after closing a losing trade, and (size >= 1.5 x that trade, or it follows two or more losses in a row that day).
CALM entry: the previous trade won, or closed more than 2 hours before. BLOWN: a liquidation.
First: do broken trades do worse than calm trades of the same person (wins, return)? Then M: NQ's move in the person's direction 60 and 240 minutes
after the entry, broken minus calm; and after a BLOWN moment, in the direction of the blown position. Four tests, t from days as clusters.
HINT: |t| >= 2.5 (four tests). Not a PASS: one pass over one period (Oct 2025 - Jan 2027, S questions only, as in S10). Known bias: the wallets are
those still alive today, so the truly blown are missing and the count of BROKEN is too low.
### S12 result -> FAIL: no hint in any of the four tests.
81 people, 8,228 trades, Oct 2025 - Jan 2027 (248 wallets seen; the rest bots, makers, or too few trades). NQ 60 min after a BROKEN entry +0.5 bp, after
a CALM one +1.8 (difference t -1.33); 240 min: difference +0.2 (t 0.07). After a liquidation -4.5 bp / -9.8 bp (t -1.05 / -0.41; only 61 cases, 20
people: too few to close that question). BROKEN wins 18 % against 43 %, but that is a few very active wallets: in the SAME person the difference is
+1 point (t 0.2, 42 people). So with this definition breaking does not even make these people trade worse, and NQ does not react to it.
One bot slipped through (875 trades of seconds, 0 % wins). Checked after the run, same verdict:
without the 1 most active: | 60 min: difference -0.7 bp, t -0.65, 717 broken | 240 min: difference +2.1 bp, t +0.74, 662 broken
without the 3 most active: | 60 min: difference +1.1 bp, t +0.49, 303 broken | 240 min: difference +9.7 bp, t +1.95, 292 broken

## Round S13 - which_days.py: on which days does the move run to the end? - written before the run
The S5 hold trade (first 5-minute close beyond the day's usual move, with it, stop 0.10 A, to 15:55). Result BEFORE cost (the S10-S11 lesson), money
shown after 1 bp. 14 things known at the entry, each split at its 2015-20 thirds, high third minus low third:
 T: TIME of the break | P: GAP size | GAP WITH the trade | NIGHT range | USED = range of the day so far | CLEAN = net move / path since the open |
 YDAY RANGE | YDAY WITH = yesterday's move in the trade's direction | YDAY CLOSE = where it closed in its range, in the trade's direction | OUTSIDE =
 distance beyond yesterday's high/low | TREND = last 10 days in the trade's direction | VOL = A against its 60-day mean | S&P = its own move from the
 open against its usual one, in the trade's direction | BAND = the usual move itself. All ranges in units of A.
CHOICE 2015-20: the largest |t|; control: results shuffled among the days 2,000 times, the largest |t| of the 14. JUDGE 2021-24: same sign, one-sided
p < 0.05 by shuffling, and the good third earns more than all trades. PASS = all. HUGE OR DEAD: 20 % at 1:10, two a week. 2025-26 not read.
### S13 result -> FAIL. Best of 14: GAP, t +2.42 (bar 2.87); judge t +0.71, p 0.23; the good third earns what all days earn after cost (+0.35 R).
## S13b - one follow-up, written before the run
GAP alone, high third minus low third (thirds of its own sample), before cost, where this question was never asked: Nasdaq 2011-14 and S&P 2015-24.
REAL only if both are > 0 and the two z values together (Stouffer) give one-sided p < 0.05. Otherwise the gap is closed.
Nasdaq 2010-2014 861 trades: small gap +0.01 / mid +0.12 / big +0.21 R, z +0.91
S&P 2015-2024 1796 trades: small gap -0.03 / mid +0.21 / big +0.39 R, z +2.59
together z +2.47, p 0.007 -> REAL

CORRECTION, after the run: S13b was badly designed. The S&P of 2015-20 is the same days on which the gap was found, so it is not fresh. By period:
S&P
  2015-20: small -0.15 / mid +0.13 / big +0.28 R, z +2.07 | after cost: small -0.23, big +0.19
  2021-24: small +0.24 / mid +0.24 / big +0.55 R, z +1.14 | after cost: small +0.16, big +0.47
Nasdaq
  2015-20: small +0.01 / mid +0.27 / big +0.51 R, z +2.42 | after cost: small -0.06, big +0.43
  2021-24: small +0.20 / mid +0.57 / big +0.43 R, z +0.89 | after cost: small +0.15, big +0.38
Fresh periods only: Nasdaq 2011-14 z +0.91 and Nasdaq 2021-24 z +0.71 (the S&P of 2021-24 is the same days again): together +1.15, p 0.13.
Verdict: NOT CONFIRMED. Same direction in every sample, never strong on fresh days. A candidate to watch forward, not a filter.
