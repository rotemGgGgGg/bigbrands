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
   reaches the bar: pass >= 85 %, median <= 10 days, funded lost <= 12 % (`rules_lucidflex50k.json`).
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
