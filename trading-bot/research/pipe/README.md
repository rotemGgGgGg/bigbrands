# The pipeline - ideas in, verdicts out

One command runs every idea in `ideas.json` through the same stages, with no hand-picking in between:

    cd C:\Users\User\bigbrands\trading-bot\research
    python pipe\run.py                 (or: python pipe\run.py my_ideas.json)
    -> pipe\out\report.md  (read it, or push it and Claude reads it)

## Periods (the Chrysos year, split so nothing is judged on the data that chose it)
- **H1** 12 Dec 2025 - 18 Jun 2026: choose.
- **H2** 19 Jun - 14 Oct 2026: judge.
- **Vault** 15 Oct 2026 - end: untouched until a variant has passed everything else.
Every result is shown both ways: the H1 / H2 split and the full year (H1+H2), the Chrysos way.

## Stages
1. **Screen (H1).** >= 30 trades, net > 0, and a t-stat above the 95th percentile of the null. The null = the same trades
   with random sides, keeping the BEST of all the idea's variants each time: a bigger grid needs a bigger t.
2. **Robust.** H2 net > 0 with t >= 1; costs doubled still > 0; every entry one minute late still > 0; at least 2/3 of
   the grid neighbours (one setting one step away) positive.
3. **Prop (LucidFlex 50K).** 2,000 reshuffles of the H1+H2 days, sizes 1-10 contracts, funded at half size. The four
   Chrysos presets (fastest pass, highest pass rate, highest funded EV, longest-lasting funded). Passes when some size
   reaches the bar: pass >= 85 %, median <= 20 days (10 until 12 Dec 2026), funded lost <= 12 % (`rules_lucidflex50k.json`).
4. **Ticks.** Joins when the tick data does (NinjaTrader historical ticks with bid / ask).
5. **Vault.** Net > 0 on days no stage has seen.
6. **Demo** on NinjaTrader, like The Algo.

## Writing an idea (`ideas.json`)
Any value written as a list is a grid: every combination is a variant.

    {"name": "NQ opening range", "market": "NQ",
     "entry": {"type": "orb", "t0": "09:30", "t1": ["09:35", "09:45"], "until": "11:00", "dir": ["break", "fade"]},
     "filter": {"prev_rth": "disagree", "weekdays": [0, 1, 2, 3, 4]},
     "exit": {"stop_range": true, "target_R": [1, 2, 3], "flat": "15:55", "min_stop": 8}}

Markets: `NQ` (traded as MNQ, $2 a point) and `GOLD` (XAUUSD as a proxy, traded as MGC, $10 per $1).
Entries now: `time_dir` (the move from t0 to t1, with or against), `orb` (opening range break or fade).
Filters: `prev_rth` (agree / disagree with yesterday's RTH candle), `weekdays`.
Exits: `stop_pts` or `stop_range`, `target_R` (0 = none), `flat`, `min_stop`.
New blocks are added to `blocks.py` when an idea needs one.

## Things to confirm
`rules_lucidflex50k.json` lists which LucidFlex 50K rules are taken from the Chrysos page and which are assumed
(payout share, cap, split, the trailing lock). Check them on Lucid's site and correct the file.

## Power mode (`python pipe\run.py --long` -> out/report_long.md)
First real run (11 Dec 2026, 1,314 variants on the Chrysos year): 0 passed. Only 2 passed stage 1 (NQ 09:30 30-min range fade) and
both died on H2. Why that run cannot find a medium edge: RDM, an edge proven over 14 years, scored t 1.40 there - six months is
too few trades. Power mode chooses on 2018-2023, judges on 2024-2025, and uses the Chrysos year only for the prop simulation.

First power run (12 Dec 2026, report_long.md): 0 of 1,308 passed stage 1. That run had a bug: stops, minimum stops and minimum
gaps were fixed POINTS tuned to 2026 prices, so in 2018-2023 (NQ 7,000-16,000, gold 1,200-2,000) the FVG ideas barely traded
(gold COMEX FVG: 1 trade in 5.5 years) and fixed stops were 2-3x wider in % terms. Now every point setting is scaled by
k = the previous close / the Chrysos-year level (NQ 25,000, gold 4,000). Re-run --long and --recent.

## Ticks (12 Dec 2026)
NinjaTrader MNQ tick exports, converted by tick_convert.py (NT8 writes UTC; checked: busiest half hour 09:30 New York in
all four files) into $EDGE_DATA/ticks/MNQ {03,06,09,12}-26.Last.npz - 551 M trades, 15 Dec 2025 -> 11 Dec 2026 (the
Chrysos year). Bid/ask at each trade only in 12-26 so far (median spread 0.50, trades 50 % at the bid / 50 % at the ask);
re-export 03/06/09-26 to get it there too. ticks.py check vs the Databento NQ 1-minute closes: |diff| median 0.25-0.50 pts,
86-92 % within 1 pt after each day's offset - the two sources agree.
Stage 4 (run.py, NQ ideas): every stage-2 pass is re-run on the MNQ ticks (ticks.replay): entry at the first trade at/after
the entry minute (ask/bid where known, else one tick worse), the stop as a market order filled at the trade that touches
it, the target as a limit filled only when price trades a tick through it, time exit at the last trade before the exit
minute. PASS = >= 30 trades with ticks and tick net > 0. Gold has no ticks yet (MGC export next).

## 12 Dec 2026: VWAP band dead; what the prop bar really asks for
VWAP band (324 variants, ~2 trades a day): 0 pass stage 1; NQ NY best on 2022-25 (t 1.69) lost $4,725 in the Chrysos
year (t -2.01); gold loses on every variant after costs. More trades a day did not make an edge, it multiplied costs.
The Algo book on LucidFlex (2026 research trades, 1 MNQ a leg): pass 24 %, funded lost 96 %. RDM alone: pass 33 %.
Synthetic check (normal daily P&L, prop.simulate): annual Sharpe 2 -> pass 66 % / 44 days; Sharpe 4 -> pass 96 % but
36 days, funded lost 23 %; Sharpe 8 -> 100 % / 20 days / 3 %; the 10-day median needs Sharpe ~15. Lucid has NO time limit,
so the 10-day part of the Chrysos bar is marketing, not a need: the real target is a daily P&L with annual Sharpe >= 4.

## 12 Dec 2026: sub-minute lab on the real 1-second MNQ bars (Chrysos year) - dead, both entry types
burst (192 variants): every variant loses ~$2.2 a trade = exactly our costs (2 ticks + $1.24); fade and follow lose the
same; win 31-33 % at 2R = coin-flip. Limit entries (1 or 4 ticks better, filled only on a trade-through) lose the SAME
$2.2: the fills come exactly when price runs through us (adverse selection eats the spread we hoped to earn).
imbalance: ~0.1 trades a day (tick-rule fraction rarely passes 0.65 over 30 s) - nothing to read. round numbers: best
H1 t +0.40, H2 -$296. Sub-minute direction has no edge for a taker or a back-of-queue maker on MNQ.

## 12 Dec 2026: Eliav's break on ticks (sec_lab brk30) - dead with his real shape too
Fresh 2-min-style break of the prior 30-min high/low, 09:30-12:30, on 1-second bars (stop entry 1 tick beyond the
level, filled 1 tick worse), targets 5/10/15 pts, stops 5/10/20, out after 30/60/180 s - the +10..+20-in-a-minute shape
that 1-minute bars could not judge (round 49/52 used a 55-pt stop). 108 variants, ~2 trades a day: best on H1 t -0.32;
follow 15/10 wins 40 % = break-even before costs; fade and follow both lose. His entry has no edge at any scale we can
measure; whatever made his P&L is not the break.

## 12 Dec 2026: level break / fade (lvl, 144 variants, NQ + gold) - dead
The zone_map hint (trader's highs/lows break more than the prices next to them) does not trade: the best NQ variants on
2022-24 are FADES at t +0.15 / 0.00, and they lose on 2024-25 (PDL fade -$1,706, t -3.27); the break variants rank lower
still once the stop entry pays its tick. Gold: every variant loses (best H1 t -2.58). The zone_map z of -2..-2.8 was
real enough to look at, too small to pay for the entry.

## 12 Dec 2026: walk-forward selection (wf.py) - picking "what works now" does not work
1,601 variants with trades, each quarter 2023-26 the top 1/5/20/50 by trailing 6/12-month t, traded the next quarter.
Best of the 8 books: 12 m / top 5, OOS daily Sharpe +0.18, +$4,298 over four years (beats random picks, which lose) -
but it is the best of 8 tries, and it lost $5,948 in the Chrysos year (LucidFlex pass 4-6 %, funded lost 100 %).
6-month top 1: Sharpe +0.07. Every book swings between big green and big red quarters: last year's winner is not
next quarter's. Momentum in strategy choice is noise here.

## 12 Dec 2026: time map + Shanghai - nothing new
time_map NQ: no 15-min slot holds on all three periods; the conditional rows that keep their sign are strong-day
continuation (10:30 after a big down open, 13:30 / 16:30 after a big up day) = intraday momentum, already in the book (NB).
time_map GOLD: only 18:00 NY "holds" - the daily reopen of the spot feed (26 % of days up, the rest flat; wide spreads) -
not tradeable. shanghai.py (Beijing clock, SGE morning): every long A->B loses on 2018-23 (t -2.7 .. -8.9 after MGC costs),
none beats random start hours; the Chrysos-year gains are gold's 2026 rally (almost every slot positive that year).

## 13 Dec 2026: the big run (run_all.py, 13 steps, commit 6e0f9b3) - nothing passes
SP model (value area + Fibonacci + liquidity/sweeps + 4 new boxes + scenarios + confluence, 1,080 variants a market),
both ways: NQ new years / NQ 2018 on / gold new years / gold 2018 on -> stage 1: 0 / 0 / 0 / 0. Best family on its choose
period: BOX contra t +1.83 (NQ new years) and BOX scenario +1.69 (gold new years); every one falls on its judge period.
Pipeline (28 ideas): report_long S1 6 -> S2 0; report_recent S1 1 -> S2 0. Walk-forward: LucidFlex pass 4-6 %.
London fix: GBPUSD and gold daily fixes nothing; gold 16:00 month-end "against the month" +8.4 bp (t 2.7) on 2018-23 but
t 0.2 on 2024-25 and only 12 days a year. Zone map: no level |z| >= 3 that holds; time map: only gold's 18:00 reopen.

## 13 Dec 2026: ML lab (ml_lab.py, ml_lab2.py) - the first forecasts that carry information; one book pays
Gradient-boosted trees on 34 trader features every 15 minutes (yesterday's value area / high / low / close, overnight
range, VWAP, round numbers, momentum 5-120 min, volatility, volume, calendar, RDM), walk-forward by quarter from 2022
(train on everything before the quarter). Random-walk check first: AUC 0.503, nothing passes.
NQ, next 30 minutes: AUC 0.535 (z +10.7), accuracy 52.6 % - the forecasts DO carry information, but a fixed edge barely
pays: edge 0.02 -$13,416; 0.04 +$5,006 (4,690 trades, Sharpe +0.31 vs random sides 95 % +0.11; 2025 -$3,321; LucidFlex
pass 18-25 %, funded lost 97 %); 0.06 +$577. Gold: AUC 0.523 (z +9.0), every edge loses ~$4 a trade = its costs.
ml_lab2 (horizons 30 / 60 / 120 min; only the 10 % / 5 % most confident forecasts, the cut-off taken from the model's own
last 6 training months): NQ 30 min top 5 %: 863 trades, win 43 %, avg $6.98, net $6,021 a micro, Sharpe +0.94 (random
sides 95 % +0.42) -> EDGE. By year: 2022 -$808, 2023 +$169, 2024 +$786, 2025 +$1,689, 2026 +$4,185; Chrysos year Sharpe
+2.73, +$3,907. Its neighbours are weak: top 10 % Sharpe +0.18, 60 min loses on both tops, 120 min no edge; gold loses
on every book. Knowledge: only the volatility-regime group matters (AUC 0.0051 lower without it).
LucidFlex on the Chrysos year (30 min, top 5 %): 1 ct pass 100 % in 182 d; 2 ct 100 % in 89 d; 4 ct 85 % in 58 d, 4 %
lost, paid $4,710; 8 ct 42 % in 40 d, 24 % lost.
It is 1 book of 18 tries with most of its money in 2026, so nobody trades it before ml_lab3.

## 13 Dec 2026: ml_lab3.py - is the ML find real? Twelve checks and the verdict rule, written before the run
The book under test is fixed (NQ, 30 min, top 5 %, quarterly re-training, seed 0); nothing is re-chosen.
 1 SIDES (Sharpe above the same trades with the sides shuffled - the long share is kept) 2 DOSE (more confidence, bigger
gross move) 3 NEIGHBOURS (tops 2-10 % x 20 / 30 / 45 min) 4 FAMILY (above the best of all 24 books when the sides are
dealt to the wrong trades, one deal for all books) 5 MONTHLY re-training 6 SEEDS (five) 7 FILLS (next minute's open, one
minute late, costs x 2) 8 SPREAD (without the 10 best trades; roll weeks) 9 NOT BETA 10 YEARS (>= 3 of 5, and 2022-25
together) 11 TICKS (the Chrysos-year trades on the MNQ ticks) 12 SISTER (the same recipe on ES).
Verdict: all pass -> REAL ENOUGH TO PAPER-TRADE. 1, 4, 7 pass + 11 not failing + at most two others fail -> PROMISING
(paper, no evaluation bought). Else, with 1 and 7 passing and 11 not failing -> NOT PROVEN, STILL ALIVE (forward trades
decide). Else -> DEAD.
Clean-up new here: contract-roll sessions (NQ.v.0 is not back-adjusted and switches at 00:00 UTC, inside the session)
and half-day dead time are dropped; y2 is repaired on the day after a roll.
Also printed: the gross edge by year in points and bp (is it only 2026, or do fixed-point costs hide it in the cheap-NQ
years?), the rule in words (a small tree that imitates the book), group and single-feature importance, LucidFlex the
Chrysos way, and THE JOURNEY (prop.journey): buy an evaluation, re-buy on a fail, trade the funded account - the share of
paths with money OUT within 40 / 60 / 90 trading days and the net after fees, reshuffled and in the real order of days.
Controls on random-walk data, before any real run:
- negative: noise -> 0 of 12 (NQ with ticks and ES), 0 of 10 (gold), 0 of 10 (ES alone).
- positive: a reversal planted in the labels after big 30-minute moves (10 % of points), costs scaled to the fake
  market's noise. 0.10 sd -> book Sharpe 1.22, 10 of 11, PROMISING (only the ES check short, its AUC z 2.3);
  0.15 sd -> Sharpe 2.63, 11 of 11, REAL; 0.25 sd -> Sharpe 4.19, 11 of 11, REAL.
What the controls say about the real run: an edge the size of the find (Sharpe ~1) can reach PROMISING, and FAMILY is
its coin-flip check (the bar sits near Sharpe 0.9-1.0); REAL needs roughly Sharpe 2+ over the five years.
A first version of FAMILY shuffled every book separately (24 independent tries): bar 1.36 on the 0.10-sd control, so a
real planted edge would have failed it. The books share trades, so one joint deal is the right null (bar 0.99).
Journey sanity: a no-edge daily series (sd $150 a micro, 4 / 4 micros) nets +$89 reshuffled and -$538 in real order
over 120 days - Lucid's structure is close to a fair bet with no edge, so a small real edge is what tips it.
    python pipe\ml_lab3.py NQ      -> out\ml_lab3_NQ.md + out\ml_lab3_NQ_trades.csv
    python pipe\ml_lab3.py ES      (a side look: the same twelve on the ES book)

## 13 Dec 2026: ml_lab3 on the real data - the ML find is DEAD (4 of 12)
NQ book (30 min, top 5 %), after dropping contract-roll sessions: AUC 0.520 (z +6.0), 906 trades, net $2,150 a micro,
Sharpe +0.30 vs shuffled sides 95 % +0.63 (p 0.47); family-wise p 1.000. 94 % of the trades are longs; always-long at the
same times makes $2,651. By year -$2,291 / +$983 / +$826 / -$406 / +$3,038 (2022-25 together -$888). Passed: neighbours,
fills, ticks (ticks = 1-minute, $3,092 vs $3,093), sister (ES AUC z +3.8, but its book loses). The ml_lab2 Sharpe 0.94 was
mostly roll-session noise plus beta. ES book: 0 of 10. The information is real, smaller than the costs.

## 13 Dec 2026: ml_lab4.py - two new ML books, written before the real run
After ml_lab3 (the model knows something, but its top-5 % book was 94 % longs and lost to always-long):
- A `debias`: the label is "the next 30 minutes beat the usual drift for this time of day" (drift from each training
  window only), so learning that NQ rises no longer scores.
- B `cross`: A + the other market's features (ES moves 5-60 min, since 09:30, vs VWAP / yesterday's high-low, NQ minus ES
  over 15 / 30 / 60 min); only the minutes both markets share are kept.
Same twelve checks and verdict rule as ml_lab3 (30 min, top 5 %, quarterly, seed 0). Two books = two tries; none is
re-chosen after the run.
Controls on random-walk data:
- A: noise 0 of 12; planted reversal 0.10 sd -> 10 of 11, PROMISING (same power as ml_lab3).
- B: noise 1 of 12 (DEAD); planted 0.10 sd -> 5 of 11 (DEAD); 0.15 sd -> 10 of 11, ALIVE (only FAMILY short).
  B has less power: its first version kept minutes without the other market, the gap (fake ES starts in 2020) told the
  model the era and it went 82 % long; now only shared minutes are kept, so it trains from 2020. A B fail at the find's
  size means little; a B pass means more.
    python pipe\ml_lab4.py NQ debias     -> out\ml_lab4_debias_NQ.md
    python pipe\ml_lab4.py NQ cross      -> out\ml_lab4_cross_NQ.md

## 13 Dec 2026: ml_lab4 real run (PC, commit 31f1320) + book C
A debias: 978 trades, +$6,260 a micro, Sharpe +0.84 = its shuffled-sides bar (p 0.050), always-long at the same times
$4,577; 2022-25 together +$4,077, 4 of 5 years green; ticks = 1-minute. 8 of 12 -> NOT PROVEN, STILL ALIVE (failed DOSE,
FAMILY p 0.80, MONTHLY, SISTER: ES top-5 % gross -0.10). But it is still 96 % longs: the MEAN-drift label is true 57 % of
the time on skewed real NQ (the model sat at P 0.577), so A is a "when to be long" book; its 42 shorts made $747.
B cross: 5 of 12 -> DEAD.
C median (try 3, added before any real run of it): the MEDIAN drift of the training window, exactly half the labels 1.
Controls: noise 1 of 12 (DEAD, 45 % longs); planted 0.10 sd -> 9 of 11, ALIVE (55 % longs).
    python pipe\ml_lab4.py NQ median     -> out\ml_lab4_median_NQ.md
C median real run: 0 of 12 -> DEAD (Sharpe +0.01, always-long at the same times $2,708 vs the book $93, ticks -$397).
What the three books say together: once long and short have to compete (C), the model has nothing; A's money is "be long
at these times" plus 42 shorts. The model does not know direction better than costs. A stays on forward watch only by
the pre-set rule; read as a long-timing filter, not a direction model.

## 13 Dec 2026: ml_lab5.py - is book A a timing edge or "be long NQ"?
A's longs against 2,000 books of random long 30-minute holds at the SAME time of day in the SAME quarter. Written
before the run: TIMING REAL = net above the 95th percentile and Sharpe > 0. Controls: the fake-noise A book p 0.79 ->
NOT TIMING; oracle-tinted longs (56 % picked where the next 30 min rose) p 0.002 -> TIMING REAL.
    python pipe\ml_lab5.py      (reads out\ml_lab4_debias_NQ_trades.csv)
ml_lab5 real run (commit 2d70c46): A's 936 longs net $5,513, Sharpe +0.76 vs random same-slot longs median -$1,994,
95 % $3,426 -> p 0.013, TIMING REAL. Caveats: 2022 equal to random (the edge is 2023-26); inside the longs the most
confident tenth averaged -$3.92 and the least confident +$4.43 (no dose); A was chosen for this test after it survived
(about 4 looks in the family, so p 0.013 is ~0.05 after that). LucidFlex: daily $8 +- $107 a micro -> the journey loses
at every size (4 / 4 real order +$197 is the best cell). A timing filter for being long NQ, not a prop strategy.

## 13 Dec 2026: prop_shape.py - an account-management algo (day-level rules on edges we already have)
Size for tomorrow = base x (cushion to the trailing floor / $2,000)^k x a slow-down near the target. Synthetic ceiling
(fat-tailed daily P&L): best rule at Sharpe 1 -> pass 88 % in 221 d; 2 -> 89 % / 92 d; 3 -> 90 % / 48 d; 4 -> 86 % / 20 d =
the bar. Without the rule at the same size: 54 / 72 / 58 / 83 %. The rule buys pass rate with time; 20 days still needs
Sharpe ~4. Real run on the Lucid-legal intraday legs (RDM, Noise Band, R31, R40; flat by 16:45 ET rules out the overnight
legs and Gotobi): rule chosen on 2012-21, judged once on 2022-26 reshuffled and in real order, with a no-edge null.
    python pipe\prop_shape.py        -> out\prop_shape.md
prop_shape real run: the Lucid-legal book (RDM, NB, R31, R40) has daily Sharpe +1.03 (2012-21) / +1.43 (2022-26).
Rule chosen on 2012-21 (eval $350 sd, cushion k 1.5; funded $100): choose 88 % in 394 d; JUDGE 2022-26 reshuffled 46 %
in 163 d, real order 34 % in 77 d, funded lost 0 %, ~3 payouts a year; null (no edge) 4 %; no rule 7 % with 75 % funded
lost. The rule is real (46 % vs 4 % null, vs 7 % without it) but the book is ~3x short of the Sharpe the bar needs.
prop_shape v2 (Asia VXN + R54L, risk per traded day; second look at 2022-26): book Sharpe +1.25 / +1.58, but judge
reshuffled 36 % pass with 62 % funded lost, real order 45 % / 30 %. Cause found: the book is in $ per micro, NQ's price
roughly tripled, so the size chosen on 2012-21 was 2-3x the risk on 2022-26. v3 sizes on the trailing 250-day vol.
prop_shape v3 (trailing-vol sizing; third look at 2022-26): book Sharpe +1.42 / +1.61. Chosen on 2012-21: eval $250 a
day sd, cushion k 1, funded $100. JUDGE reshuffled: pass 100 % in 150 d, funded lost 0 % -> the bar WITHOUT the days;
real order 69 % in 139 d; null 13 %; no rule 24 %. First prop result that meets pass + lost; 150 days, not 20, and the
funded size ($100 sd) pays ~1.7 times a year - the funded side was not optimised for money yet.
Next: + RDM and Noise Band on ES (MES), unchanged rules (prop_shape.py ... RDM-ES NB-ES).
+ RDM-ES and NB-ES (rules unchanged, MES): the book got WORSE - Sharpe +0.93 / +1.32 (was +1.42 / +1.61); judge 100 %
in 289 d (was 150), real order 41 % (was 69 %). On ES the two legs are weak (+$5.65 / +$3.36 a day vs sd $139 / $96) and
they fire on the same days as their NQ twins: correlation, not diversification. Dropped. Best book stays the 6 NQ legs.
Without the RDM legs (NB-NQ R31 R40 ASIA-VXN R54L NB-ES): Sharpe +0.84 / +1.48, judge 98 % in 182 d, real order 52 %
- worse than the 6 NQ legs with RDM (+1.42 / +1.61, 150 d, 69 %). RDM stays.

## 13 Dec 2026: reversal_map.py - where did each day really turn?
From the day's real RTH high and low back to what was there (distance from the open, overnight high/low, yesterday's
high/low/close, the 09:30-09:45 range, the clock, round numbers, all in 20-day ADR), against the same day with its
1-minute moves shuffled inside 30-minute blocks (same volatility at each hour, random path). Zone = z >= 3 in 2018-21 AND
2022-26, same sign. Random walk check: 0 zones.
    python pipe\reversal_map.py NQ
reversal_map real run: NQ 0 zones (2,296 days); ES 1 zone - fewer day highs at 15:30-15:45 than a random path (z -3.7 /
-4.7), a "where it does NOT turn" fact with no trade in it. Daily extremes sit where a random path with the same hourly
volatility would put them: no level we measure (open, overnight, yesterday, opening range, round numbers) attracts them.
Next: reversal_vol.py - HOW the day turns: volume and speed at the real extreme vs block-shuffled days where each minute's
move keeps its own volume. Random walk check: nothing (|z| <= 2.4, no line in both periods).
    python pipe\reversal_vol.py NQ
reversal_vol real run: the day's real high / low comes on far more volume than shuffled days with the same moves - the
extreme minute 1.31-1.87x normal vs 1.10-1.33x (z +16 to +28), both periods, NQ AND ES; lows stronger than highs. The
first strong, both-market, both-period signal of the whole research. Trap: every new high may come on volume (stops,
breakouts), the final one just being the last. climax.py tests it in real time: at every new day high / low 10:00-15:00,
(1) do high-volume ones end up final more often, (2) fade them (12 variants, chosen 2018-21, judged 2022-26, null = random
new extremes of the same day without the volume condition, family max). Random walk: final rate flat across volume
fifths (4.1-4.7 %), DEAD.
    python pipe\climax.py NQ
climax real run: (1) high-volume new extremes do end final a bit more often (top fifth 5.6-6.6 % vs 3.4-5.0 %) - real
but small; (2) fading them loses on both markets and periods (NQ judged t -1.58, ES -2.83) -> DEAD. Caution on its null:
"a random new extreme of the same day" picks among all of the day's new highs, which uses knowledge of the whole day (a
day with one new high hands you the final high), so its t +3..+8 is NOT a real lead. climax2.py tests real-time
versions only: fade the first QUIET new extreme (ratio <= 0.5 / 0.8 / 1.2) vs fade the first new extreme after 10 / 11 /
13:00, random-side family null. Random walk: all lose costs, DEAD.
    python pipe\climax2.py NQ
climax2 real run: DEAD on both. NQ chosen QUIET <= 0.5 (t +0.67 vs family bar +1.75) -> 2022-26 t +0.09; ES -0.21 -> -0.74.
Fading the first new day extreme loses on both markets (NQ 2022-26 t -0.9 to -4.0, ES -3 to -6): new day extremes
continue a little, not enough to pay costs going with them. Volume at the real extreme = participation, not exhaustion.
climax3 (climax2.py --slow): the other reversal_vol signature - the real high is reached slowly. Random walk: DEAD.

## 13 Dec 2026: window_map.py - stage 1 of our own Chrysos: which windows move, and with what character
Every 1-minute candle of every day, 24 hours (Asia / London / New York), in 30-minute windows: range vs the cost of a
round trip, VR (5-minute variance / 5 x 1-minute variance: > 1 moves continue, < 1 they come back), lag-1 autocorrelation;
z from day bootstraps. Three periods must agree: the last two months, the Chrysos year, 2022-24. climax3 (slow approach)
on random walk: DEAD. Random walk window map: 0 windows with a character.
    python pipe\window_map.py NQ / GOLD / ES
window_map real run: 0 windows with a character on NQ, ES and gold. Median VR 0.95-1.02 in every period; |z| >= 3 in at
most 0-6 of 45 windows per period, never the same window in all three. Movement is plenty (NQ range per 30 min = 66x
the cost in the last two months, 22x in 2022-24) but at the 1 -> 5 minute scale every window of the 24-hour day is a
random walk: small moves neither continue nor come back more than chance. A small-trade edge cannot come from the
clock or from the price path alone at this scale.

## 13 Dec 2026: flow_bars.py + flow_lab.py - small trades from the REAL aggressor side
flow_bars: the MNQ tick files with bid / ask -> 1-second bars with buy and sell volume (trade at the ask = a buyer hit, at
the bid = a seller, inside = tick rule). flow_lab: ABSORB (at the day's high, heavy buying, price does not move -> fade),
DRIVE (heavy net flow and price moving with it -> follow), EXHAUST (heavy volume makes a new high, then 5 s without one ->
fade); W 10 / 30 s, K 3 / 5 x normal, target 4 / 8 ticks, stop 1.5x, 120 s max; entry at the ask / bid, target only on a
trade-through, stop 1 tick worse; choose on the first half of the days, judge on the second; random-side family null.
Costs: NQ mini by default ($4 on a $5 tick = $0.40 per MNQ-sized unit; Lucid allows 4 minis) - on micros $1.24 = 2.5
ticks a round trip, which eats any 4-tick target. --micro for micro costs.
Controls (proper tick random walk, bursty arrivals, heavy-tailed sizes): noise -> DEAD (losses = costs). A first fake built
from 1-minute bars said ALIVE (81 % win) - its ticks visit each minute's high then fall back, a generator artefact; the lab
had no look-ahead. Planted flow edge (price leans with the last 30 trades' net flow): 0.08 -> DRIVE win 53 % -> 61 %, 0.15
-> 69 %, but net still ~0: small trades need an edge above ~1.5 ticks a trade after the spread and the stop tick.
    python pipe\flow_bars.py     (once; today only MNQ 12-26 has bid / ask)
    python pipe\flow_lab.py
flow_lab v2: + HIDDEN (price moves against the aggressive flow -> a passive player pushes it -> follow), + BIGPRINT (one
trade >= 20 / 50 lots -> follow its side; flow_bars now keeps each second's biggest trade and its side), stops 1 / 1.5 /
3 x target (3 x = the high-win-rate shape the user asked for: target 4 ticks, stop 12, win ~67 % on noise). 120 variants,
one family null. Random walk: DEAD.
flow_lab real run (MNQ 12-26, 66 days, mini costs): all 120 variants lose, VERDICT DEAD (chosen DRIVE 30s target 8 stop
24: choose t -0.15 vs bar +1.18, judge t -1.05). Win rates at target = stop were 7-25 %: entry at the ask / bid with a
median MNQ spread of 2 ticks (0.50, from the export) plus the trade-through target and the stop tick = ~3-4 ticks a round
trip before the commission. A taker cannot scalp MNQ. Added INFO: the mid-price move after each signal with no costs, so
we can see whether the flow carries information at all (then the question becomes how to enter, e.g. passively).
flow_lab INFO on the real 66 days: mid move in the signal's direction - DRIVE +2.1 / +2.5 / +0.2 ticks at 10 / 30 / 60 s
(t 1.4 / 0.8 / 0.0), EXHAUST +3.1 / +7.9 / +8.2 (t 1.0 / 1.8 / 1.2, 417 signals), HIDDEN -6.7 / -3.2 / +1.6 (t -1.3 / -0.4 /
+0.2), BIGPRINT ~0 (14,689 signals). No family carries information with t >= 2 on 66 days; EXHAUST is the only hint and
needs the other three contracts (re-export with bid / ask) before it means anything. Median spread at the signals 2 ticks.
flow_lab on all four contracts (256 days, 2025-12-16 -> 2026-12-11): every trade variant loses (VERDICT DEAD). INFO: EXHAUST
- the fade after a volume burst makes a new day high and stalls 5 s - moves the mid +2.5 / +5.2 / +10.3 ticks the fade's
way at 10 / 30 / 60 s (t 2.0 / 2.4 / 3.3, 1,762 signals): the first information before costs in the order-flow work. 1 of
15 INFO cells and seen on all days, so a lead. DRIVE, HIDDEN ~0; BIGPRINT slightly against its side (t -2.6 at 60 s).
exhaust_lab.py: EXHAUST held a fixed 30 / 60 / 120 / 300 s (no small target), each half, each month, median and trimmed
mean, best-10 share, random-side family null. Random walk: below the bar.
    python pipe\exhaust_lab.py
exhaust_lab real run exposed a data fault, not an edge: medians of exactly -$20.90 = the 40-tick stop hit at once. Some
export rows carry bid / ask = 0: a 0 bid made a short "enter at 0" and stop out immediately, a 0 ask made every trade a
"buy", and the mid jumped - so flow_lab's INFO (EXHAUST t 3.3) and every flow result so far are suspect. flow_bars now
keeps only real quotes (both > 0, not crossed, spread <= 20 ticks, trade within 20 ticks of the mid), prints the share it
drops, and takes each second's last REAL quote; aggressor side from real quotes only (else the tick rule). Re-run all.
flow re-run with real quotes only: pending (python pipe\flow_bars.py, flow_lab.py, exhaust_lab.py).

## 13 Dec 2026: stdv_avp.py - the user's STDV session bands x AVP Pierce
STDV (TradingView "STDV session V1.12"): open +/- 0.5 / 1 / 2 x open x IV x sqrt(1/D). On the AVP Pierce v1 book: CONF
(entry within 0.05 / 0.10 / 0.20 EM of a level: 0.5 / 1 / 2 / all), OUT (fade only from beyond 0.5 / 1 SD), TGT (target =
the nearest SD level toward the anchor); x anchor NY 09:30 / 18:00 open x D 252 / 365 x IV 23 % fixed / VXN = 120 variants.
Two splits (choose 2011-22 judge 2023-26; choose 2023-24 judge 2025-26). Null for a filter = random subsets of the base
trades of the same size, family max. Random walk: DEAD on both splits.
    python pipe\stdv_avp.py
Second fault, the real one: medians stayed at -$20.90 with only 0.2 % bad quotes. Bogus trade prints (up to thousands of
points from the mid - spread legs / bad ticks) sat inside the 1-second highs / lows and "touched" every stop. flow_bars now
drops trades more than 20 ticks from the last real mid and prints their share. Fake check (0.3 % prints at half price):
dropped, medians normal. Re-run flow_bars, flow_lab, exhaust_lab.

## 13 Dec 2026: factory369.py - Tesla's 3-6-9 as a full theory + 600 deliberately dumb rules (the user's choice)
TIME (minutes whose digital root is 3/6/9), OPEN (minute 3, 6, 9, 33 ... 99, 369 after 09:30), LEVEL (open +/- 33/66/99/369
points, fade or break), DATE (date digital root 3/6/9 long or short), VORTEX (Rodin 1-2-4-8-7-5 vs the 3-6-9 axis); each
CONT and REV, exits 33/99, 66/33 (high win), 36 min; every 3-6-9 rule has twins (2-5-8, 1-4-7, N +/- 1, D 30/60/90/300).
336 theory rules + 600 random dumb rules (candle colour at a round hour, weekdays, last price digit, moon, fib 0.618, angel
minute :11, with / against). Choose 2018-22, judge 2023-26; only money-making counts (t >= +2 then t >= +1.5), against
chance. Random walk: 3-6-9 0/122 and twins 0/214 at t >= 2; dumb 2 of 219 (chance 5.5), 0 held.
    python pipe\factory369.py NQ   (also ES, GOLD; ~1-3 min each)

## 13 Dec 2026: results - 369, the dumb factory, STDV x AVP, EXHAUST
factory369 (NQ, ES, gold): 3-6-9 rules with t >= +2 on 2018-22: 0 / 122 on every market; twins 0 / 214; rules that passed
2018-22 AND held 2023-26: 0 of 336 on all three. Dumb factory: 2 / 3 / 0 of ~232 rules passed 2018-22 (chance 5.8), none
held. Tesla's numbers do nothing, and neither do candle colours, weekdays, moons, fib 0.618 or "angel" minutes - fewer
pass than chance (costs). The bar works: random rules do not get through it.
stdv_avp: DEAD both splits (2011-22 -> 2023-26: chosen +0.04R vs bar +0.65R; 2023-24 -> 2025-26: +0.70R on 13 trades vs bar
+1.03R, judge +0.03R). Two STDV-confluence cells were positive in both 2023-24 and 2025-26 (CONF 0.05 x 0.5 / x all, NY 365,
23 %: +0.54 / +0.51R and +0.43 / +0.55R on 30-40 trades) - inside the 2023-26 regime where the base book is also positive
(+0.23R; 2011-22 -0.13R). Below the family bar: noted, not alive.
exhaust_lab after dropping bogus prints (0.08-0.16 %, largest 65-89 pts): unchanged - medians still at the 40-tick stop:
fading a volume burst at a new high gets run over (10 pts against within a minute, more often than not). DEAD.

## 13 Dec 2026: night_factory.py - millions of variants, judged against a placebo factory
19 triggers (AVP pierce, STDV 0.5/1/2, OTE, FVG retest, fib 0.618, VWAP cross, RSI extreme, ORB, yesterday's high/low, new
high/low after 11:00, 3-6-9 times, 3-6-9 level, EMA cross, value-area edge, POC) x CONT/REV x up to 4 (or 5) of 40
confirmations (with-the-trade VWAP / EMA / RSI / POC / gap / candles / moves, regime, time buckets, calendar incl. 3-6-9
dates and minutes and the moon, near STDV / fib / FVG / AVP / round numbers) x 6 exits. One matrix: every event computed
once, every variant a mask -> ~23 M (k 4) or ~170 M (k 5) variants a market. The same factory on coin-flip sides counts
luck. Stages: choose t >= 3, judge t >= 2, double costs, ES, LucidFlex. Random walk, k 3 (2.4 M variants, 30 s): real 80 vs
placebo 95 at stage A, 0 vs 1 after judging.
    set NF_KMAX=5
    python pipe\night_factory.py
night_factory real run (k 5, 173 M variants, 5 minutes): A real 29,306 vs placebo 7,154; B (judge 2023-26) 2,929 vs 157;
ES-confirmed 116. Most survivors are copies of one rule: RSI(14, 1 min) > 75 / < 25 before 10:30 with price outside the
Bollinger band -> go with it, hold to 15:55 (231 trades, judge t 2.9, ES t 1.3 / 1.6; LucidFlex 71 % pass in 107 d at 2
micros) = morning momentum, the Noise Band / RDM family. FAULT found before using the survivors as a book: stage B filtered
on 2023-26, so any book of survivors "succeeds" on 2023-26 by construction (on random data: Sharpe +3.1). Fixed: choose
2018-21, confirm 2022-24, HOLDOUT 2025-26 seen by nothing; night_book judges the book there (random data now: seen +4.8,
holdout -4.0). The family-level count (real vs placebo) was valid in both versions: the placebo went through the same filter.

## 13 Dec 2026: night_mega.py - the night factory x30 (billions of variants, three markets, 24 hours)
40 triggers (NY + London + Asia), 64 confirmations (incl. the sister market NQ <-> ES, gold <-> NQ), 10 exits, CONT / REV;
k 4 ~0.9 billion, k 5 ~8 billion variants a market. Choose 2018-21, confirm 2022-24, double costs, HOLDOUT 2025-26; placebo
factory at every stage. A first version had LOOK-AHEAD in the London / Asia triggers (gap, 09:30 open and the full overnight
range used at 03:00): on random data it showed 969 survivors vs 0 and holdout t +12. Fixed - pre-09:30 confirmations use only
what is known at that minute; random data now 67 vs 69 at stage A, 1 vs 0 after confirming.
    set NM_KMAX=5
    python pipe\night_mega.py NQ ES GOLD

## 13 Dec 2026 · night_factory re-run with a holdout (night_book)
- Real 2,987 vs placebo 87 survivors (34x); 622 confirmed on ES; 47 distinct after folding copies (corr > 0.6).
- 2025-26 holdout (no stage saw it): 29 / 47 positive (62 %), mean Sharpe +0.40. Morning momentum (RSI extreme, continuation to 15:55) holds at +1.0 to +1.5; the top judge-t rules (PDHL + 3-6-9 minutes, t +4.6) fail.
- Book of 47: Sharpe +4.90 seen, +1.14 holdout, below RDM-NQ alone (+1.35). LucidFlex 19-28 % pass. Verdict: real but the same family as RDM / Noise Band; not the Chrysos edge.

## 13 Dec 2026 · analog_days (time machine) - DEAD
- K most similar earlier days -> trade their majority; 448 variants x NQ / ES / gold vs random-neighbour placebo.
- Choose + confirm survivors: 0 vs 0 on every market; real - placebo ~0 everywhere, slightly negative on the 2025-26 holdout. Positive control found (t ~ +10), random data clean. Day shapes carry no memory.

## 14 Dec 2026 · night_mega (6.6 B variants x 3 markets) + mega_book - DEAD
- Survivors real vs placebo: NQ 39,574 vs 2,311 (17x) | ES 897 vs 93 | gold 7 vs 9.
- mega_book (NQ, 400 distinct): beat their always-long twin 50 % on 2025-26; book Sharpe +7.84 seen -> +0.62 holdout (+0.48 without drift); with RDM + NB: +1.28 vs RDM + NB alone +1.31. Nothing new holds.

## 17 Dec 2026 · eliav_clone + eliav_factory, and a fake-data warning
- The old random-walk fake (scratch fake3) is NOT fair for small targets: its 1-minute high / low reach past the path, so a
  +5 / -80 bracket from the close earns +1.23 pts a trade (t +8) on it. Small-target tests must use path-built bars
  (fake_fair: 30 sub-steps a minute; the same bracket: -0.21, t -1.2 = the cost). Earlier fake checks with wide,
  range-scaled exits are not affected much; any small-target fake check before today is.
- t for small-target / far-stop brackets now uses max(sample variance, tg x sl): a run of identical small wins has ~0
  sample variance and an exploding t (t 725,603 on 16 trades before the fix).
- eliav_factory on fair fake data: 0 real / 0 placebo survivors; on the unfair fake (a planted small-target edge): 16 vs 0.
- 17 Dec, after the first real run (516 M bots): its leader "BRK1_15 CONT + mom_with + second + winA, +5/-55" (2025-26:
  422 trades, 96 %, t +2.4, Lucid 5 MNQ 83 % / 0 %) was LOOK-AHEAD: "second" counted the window's breaks after the entry,
  "gapbig" used the 09:30 open before 09:30, "quiet / wide" used today's later ranges. Written causally (eliav_one.py) the
  rule fires 23 times in 2018-24 and 4 in 2025-26. Fixed in eliav_factory; the first run's survivors and holdout are void.
- eliav_match.py: his record as a fingerprint (no losing trade 12 Nov - 15 Dec, a losing day 16 Dec) over every
  eliav_factory bot, with an automatic causality test (events rebuilt from data cut at the event minute) before anything.

## prop_factory: the daily loss limit counts the open loss (fixed 18 Dec 2026)
Until 18 Dec, `day_series` checked Lucid's daily loss limit only against each trade's closed result. A trade that went
past the DLL while open and then reached its target was counted as a winner. At large sizes the DLL sits well inside
the stop: on 150K at 100 MNQ, $2,700 is 13.5 points against a 40-point stop. So the old runs were strongly optimistic.
`eliav_factory.outcomes_w` now also returns each trade's worst open P&L before its exit (conservative: the exit
minute's full adverse range counts). `prop_factory` ends the day at −DLL when closed P&L plus that worst open P&L
reaches it. `PF_INTRA=0` restores the old check, for comparison only. Trade results are unchanged (1,200/1,200
identical). Fake data, 150K, quick grid: median net a year +$12,730 → −$1,799; strategies above $0 100% → 16%.
The 50K / 100K / 150K results from 17-18 Dec are void until they are re-run.
