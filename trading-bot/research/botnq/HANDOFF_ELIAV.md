# Handoff: Eliav's "BOT NQ" - what he shows and sells (as of 23 Dec 2026)

## CONCLUSIONS - read first (updated 24 Dec 2026)
0. **The rebuilt bot's profit depends on a perfect fill (24 Dec 2026, payout/README.md).** Every tick table below fills at the very tick that touches the level.
   10 to 100 ms later, +4 / -60 falls from $3.77 to $0.20-0.87 a trade (not distinguishable from zero), and all six MFFU accounts lose money after fees.
   Random and fixed-hour entries lose too, so the prop structure alone does not pay at MFFU's list prices.
   A limit order at the edge instead of a stop order does not save it: all 18 account results on the tick year lose (payout/limit_fill.txt).
0b. **His own fills (his_fills.md): the stories print no fill price, only arrows and day totals, so entry distance is bounded, not measured.**
   His bars fit a touch fill (23 of 24) and a fill up to ~2 seconds late (21 of 24) about equally. The day totals of 17, 18 and 19 Nov cannot be exact +3 or +4 trades at any size
   (if shown before fees), and the +$3,647.78 of 23 Nov cannot be +4 at all. So the exit is not simply +3 / +4; what it is remains open.
0c. **Wide search with realistic fills (wide/README.md, wide/REPORT.md): 77M combinations of the range-edge touch, nothing passes all the rules.** Main track 4 of 20 frozen picks
   positive on the tick year, none beats 95 % of random entries. One order-flow pick beat the random entries, but its rule without the flow filter loses on the 26 earlier months.
0d. **Why his profit per trade changes (pnl_size.md): a fixed target with a fixed size is out, the real rule is not found.** $32 to $548 a trade on one account. 2 Nov shows at
0e. **Longest winning streak + OpenMarket indicator (streak/README.md).** Target 4, stop 200, 1 add, 09:00-10:05 range, no Thursday, with the 1H structure: 397 trades, 0 losers over 38 months. Target 10, stop 300, 2 adds, no Wednesday, with the day direction: 507 trades, 7 losers, longest 167. Both chosen after the tick year was seen; without the filters A loses money in the last year; one full stop = about 98 average wins. This is not Eliav's rule.
0f. **Version B failed on unseen years (streak/README.md, top).** 2011 - Oct 2023, price-scaled, costs scaled: 2,206 trades, 95.0% wins, -4.2 points a trade; ES loses too; repeating the search in 13 eras gives near-perfect picks that lose in the next 12 months in 12 of 13. Any funded simulation of B must also be run with the old years' trades.
   least 5 counted trades for 4 signals and a small losing one, which fits split orders or adds. 46,305 models of exit, adds and size: none beats shuffled dollars clearly.
   Weak lead: target or size grows with the 5-day range. One day of his order list (time, side, quantity, price) would settle it.
0u. **Honest money for the current version, and half size on fresh levels (streak/moreold.py, oldticks.py, oldmoney.py, near.py, 25 Dec 2026).**
   Ticks weaken 0t: at 10:05 levels 10+ minutes old give 239 trades, 5 losers, +9.3 (tick year 86 / 1, +7.5), fresh 235 / 2, +11.1. At 10:00, 10:03, 10:07 and 10:10 the fresh ones are weaker than the old over the whole period; in the tick year that holds at 10:03, 10:07 and 10:10, not at 10:00.
   No more trades of the old-level kind: 672 versions, rank correlation before / last year -0.09.
   Two $300 accounts, 24 months, plan of 0s (first account 10, keep $15,000). At 10:05: paid 97 %, both burned 3 %, median $45,283. Range ends 10:02-10:08 without 10:05: paid 60 %, both burned 44 %, median $3,115; last-year weeks paid 43 %. All ends 09:50-10:20: paid 38 %, both burned 70 %, median -$600. So the money of 0s depends on 10:05 itself.
   HALF SIZE on levels under 10 minutes old, first account 8: near ends paid 84 %, both burned 11 %, median $10,084 (last-year weeks 70 %, 22 %, $3,426), first payout median month 14.4 instead of 12.3; at 10:05 month 11.2, median $23,574. The better plan if 10:05 is partly luck. The simulation allows half contracts.
0t. **Why 10:05 is special: the AGE of the level (streak/robust.py, oldlevel.py, agecheck.py, 25 Dec 2026; minute bars).**
   Range end moved minute by minute 09:50-10:20: on average 14 losers of 472 (97 %) and about +5 points a trade, half of what 10:05 shows. Use that as the realistic expectation of the current version.
   Levels at least 10 minutes old at the range end: every one of the 31 ends is profitable, before and in the last year (+9.7 / +10.5, worst end +5.9 / +4.9). The ends share most trades, so this is not 31 independent tests. Fresh levels (under 10 minutes): about +1.9 / -4.6 over the ends, yet at 10:05 itself 232 trades with 3 losers: that part looks like luck.
   Current version with levels 10+ minutes old only: 239 trades, 4 losers, 98.3 %, +10.7 a trade, last year 86 of 86; but half the trades, so slower payouts. Not run on ticks.
   It does NOT generalise: the running extreme at any time of day (1,536 versions) is about zero in the last year, rank correlation 0.07; the same fixed rule on ES loses at every age.
0s. **Two $300 accounts at most, one burn accepted, best size in every state (streak/smart.py, simple.py, middle.py, 24 Dec 2026). Bar used: $3,800 a month.**
   Dynamic programming over balance, floor, day and which account; plans chosen on weeks to Dec 2025 with losers doubled, checked on last-year weeks. It gave the idea of leaving profit inside and growing; a simple rule does about as well.
   RULE: entries of 0r (08:45-10:05, to 12:00). First account 10 MNQ in the evaluation; second account 5 / 7 / 10 by the room; funded 5 until the floor locks at +$100; then 1 MNQ per $1,000 of balance; first payout at once, afterwards keep up to $15,000 inside and withdraw the rest.
   Random 24 months of all weeks / last-year weeks: first payout median month 8.6 / 9.8, first account burned 50 % / 61 %, both 4 % / 11 %, net year one $1,266 / $606, year two $3,591 / $2,695 a month, bar reached 50 % / 22 %. Withdraw everything instead (keep $4,750): year one $3,217 / $2,086, year two $1,005 / $815 a month. Keep $10,000: year two $2,461 / $1,901.
   Real 37 months: 1 account, 0 burned, first payout month 6.9, $98,949 net (withdraw everything: $32,092). That is one lucky order of the weeks used to build the strategy.
   LIMITS: at 1 MNQ per $1,000 one full loser takes about 96 % of the balance. If the firm moves the trader live at 10 % a month (assumed, money inside then counted as zero) the 24-month mean falls from $44,363 to $9,274, median $186.
   BIGGEST LIMIT: range end 10:00 or 10:10 instead of 10:05: both accounts burned 55 % and 72-74 %. Range start 08:30 or 09:00 is fine. Other exits and the 1,242-trade version are worse.
0r. **ONE account only (streak/audit.py, hours.py, one.py, one2.py, one_final.py, 24 Dec 2026). Corrects 0q: 8 then 5 MNQ loses the first account in 37 % of the start weeks, so it is not a one-account plan.**
   Audit: strategy and account written again from the raw bars without the other scripts: 499 of 499 trades identical, account results identical. It does not test the choice of the rules, only the code.
   PLAN: range 08:45-10:05, last entry before 12:00, rest as 0q. 471 trades, 7 losers, longest 165, +10.78 a trade (with ticks: 474 / 7 / 165 / +10.21; last year on ticks 2 of 148, +7.99).
   Evaluation size by the room (balance - floor): 5 MNQ under $5,500, 7 to $7,500, 10 above; funded 5. Whole period: never lost, first payout month 9.8, 67 payouts, $34,125 net. 110 start weeks, 24 months: lost 5 %, first payout median month 9.2 (8.1 - 10.4), net median $17,234, late half $8,021. Random paths from last-year weeks only: lost 16 %, median month 10.
   Fixed 3 MNQ: never lost, median month 16.7. No plan out of 42 strategies x 532 sizes with 5 % or fewer lost is faster than about 9 months.
   WEAK POINT: the range end is a spike. Ends 09:55 / 10:00 / 10:05 / 10:10 / 10:15 (start 09:00, to 13:00) give +1.6 / +6.1 / +9.8 / +4.8 / -1.2 a trade. Fills 4 points worse than the level: 16 losers, +7.9; 6 points: 23 losers, +4.4. Rotem asked to leave 2018 out from now on.
0q. **Version B made faster (Rotem's favourite: 507 trades, 7 losers). streak/more.py, more_filter.py, speed.py, effic.py, starts.py, chosen.py, 24 Dec 2026.**
   MORE TRADES: not found. 60 families of extra entries (other ranges, touches again, pullbacks, fixed times): all add losers. 28,304 range x filter pairs: 113 look as good as B to Dec 2025, shuffled outcomes give 130; in the last year those 113 go from 0.7 % to 2.8 % losers and -3.7 a trade.
   FASTER BY SIZE: B with ONE add at -20 and stop 250 (chosen after seeing all periods): 504 trades, 9 losers, longest 167, +9.91 a trade (B: 507 / 7 / 167 / +10.74); ticks of the last year 3 losers of 156, +8.13 (B +8.04). One contract less in a loser, so a bigger size fits.
   $200 150K account, MFFU Rapid rules, real 37 months: safe track (B stop 200, 3 MNQ) 1 account, first payout month 14.5, $12,078; new 8 in the evaluation then 5 funded: 1 account, month 7.7, 70 payouts, $35,466; 10 then 5: month 6.5, $36,606; 8 then 4: month 8.3, $27,309. 6 funded breaks it (4 accounts).
   110 start weeks, up to 24 months, 8 then 5: first payout median month 8.2, two accounts or fewer 83 %, never burned 63 %, losing 9 %; net early half $19,899, late half $9,290. 2,000 random years with two accounts: payout within the year 69 %, both burned 29 %; losers twice as often 46 % / 46 %; 2018 - Oct 2023: 5 % / 97 %.
   A first payout needs about $14,100 of profit ($9,000 target + $4,600 buffer + $500), so nothing safe pays within 6 months. Neighbours: add at 15 about the same, 25 and 30 weaker. B itself still loses on 2018 - Oct 2023 (0f).
0p. **At most TWO $200 accounts, money fast (streak/fast.py, fast.txt).** Rotem's goal, 24 Dec 2026. 396 plans: stop 100/150/200/300 x size in the evaluation x size when funded (fixed, or a share of the room left).
   No plan gets there: the best has a payout within 3 months in 31 % of the starts and within 6 months in 54 % (10 % and 30 % with half the edge).
   Chosen: 6 MNQ in the evaluation, 4 when funded, stop 200. Payout within 6 months 45 %, within a year 57 % (half the edge 54 %); median year +$4,297, bad year -$400, both accounts burned 48 %. Old market: a payout in 3 % of the starts.
   Second half of the starts averages only $1,397 a year against $10,304 in the first. Stop 300 with 6 then 4 looks better on the last 3 years (70 %, +$10,569) but worse with half the edge (41 %), and was picked out of 396: not adopted.
   SUMMARY_BEST.html is now built by streak/summary_data.py + summary_page.py (edit summary_page.html, not the output). Runs without a loss: longest 65 (9 Apr - 3 Jun 2024), average 15, median 10.
0o. **One-year scenarios for 0m on MFFU Rapid 150K (streak/scenarios.py, scenarios.txt).** Every start day, 12 months, net after account prices, today's fee.
   Like the last 3 years: 2 MNQ median -$463 (83 % of starts see no payout in a year), 3 MNQ -$463 (55 %), 4 MNQ +$2,923, 5 MNQ +$4,866, 6 MNQ +$7,821, 10 MNQ +$10,227. Half the edge: 4 -$926, 5 -$850, 6 +$1,537. Old market: all sizes lose.
   So 2-3 MNQ is too small to pass a $9,000 evaluation inside a year; the 38-month totals in 0m hide that. Starts overlap and come from one three-year path, so sizes next to each other differ by noise.
   **Rotem pays $200 for an account, not $463 (scenarios_200.txt):** last-3-years median 3 / 4 / 5 / 6 MNQ = -$200 / +$3,449 / +$5,655 / +$8,873; half the edge -$400 / -$400 / +$728 / +$2,928; old market -$600 / -$1,000 / -$1,200 / -$1,800. Any fee after passing is not included.
0n. **What changed around October 2023 (streak/regime.py, regime_risk.py, 24 Dec 2026; 0m on 2011 - Nov 2026, scaled by price).**
   Fees explain part: at today's level and fee, 2018 - Oct 2023 is -0.57 a trade instead of -1.69, and 2011-17 is -1.29. So before the change there was NO edge, rather than a strong opposite one.
   The best break point is April 2024, not October 2023: -1.08 before, +7.71 after; shuffled months give as strong a break in 0.4 %. BIASED: the exit and the day rule were picked on data after Oct 2023, which itself makes a break. Best 37 months before Oct 2023: +1.16.
   No early sign found: 20 measures (range, trend, night share, returns, follow-through, the bot's own last 20-250 days) x 6 cuts, each cut from the measure's own past. 6 of 120 are positive in all four eras; measures shifted in time give 9.
   Best single one: trade only when the last 60 days' return is in the low third of its past (+2.6 / +1.8 / +10.6 / +16.2 by era), but shifted measures do as well in 38 %.
   If the old market returns: 3 MNQ on 2018 - Oct 2023 = 17 accounts bought, 2 payouts, -$6,426; 2 MNQ = 9 accounts, 0 payouts, -$4,167. No start day makes money.
   KILL SWITCH that would have worked: stop for good after a drop of 900 points per contract from the peak. Old markets: every start stopped, median after 5-7 months, median result -351 / +111, worst about -1,050. Since Oct 2023: never triggered (largest drop 694).
   The 900 was set after seeing 694, so the "never triggered" part is by construction.
0m. **BEST VERSION SO FAR: 0l + only WITH THE DAY (long only if the level is above the 18:00 open, short only below), stop 200 (streak/ideas*.py, 24 Dec 2026).**
   Bars, $1.90, realistic fills, one position: 33 trades a month. To 15 Dec 2025 +4.90 a trade, 94 % wins; next year +10.44, 93 %; largest drop 600-700 points against ~1,150 without the rule.
   Ticks, 16 Dec 2025 - 11 Dec 2026: +12.56 / +10.81 a trade at 0.25 / 1 s delay (t 3.6 / 3.1), 92 / 89 % wins, winners average 25, ~2 big losers a month, both halves positive. Stops 100-300 all positive.
   Luck: 0.9 % of random filters of the same size give as many points, 5 % as few big losers; about 16 day rules were tried, and the rule was already known from version B, found on these same years.
   Accounts, 38 months, MFFU Rapid 150K: 2 MNQ 1 account, 0 burned, 22 payouts, $16,760 net; 3 MNQ 2 accounts, 1 burned, 26 payouts, $23,164; 6 MNQ 10 accounts, $48,296; 10 MNQ 21 accounts, $49,979.
   AGAINST IT: 2018 - Oct 2023 still loses (-1.69 a trade; 2018, 2019, 2020, 2023 negative). None of 900 stop / time / escape versions is positive both before and after Oct 2023.
   IDEAS THAT DID NOT HELP: leaving after 3-24 candles, a stop on a candle close, stops of 60-100, stops by range or daily range, stopping after a loss, weekdays, CPI / jobs days, pairs of filters (no better than shuffled measures).
   Mixed: escape at the entry price after 4 candles gives fewer big losers (1.4 against 1.8 a month) but fewer points in the choosing period.
0l. **BEST LEAD: leave at the first 5-minute candle that CLOSES in profit, stop 200, his two entries, no filter (streak/bar_exit*.py, his_candle.py, 24 Dec 2026).** Rotem's idea: exit by the candle, 10-20 points a trade.
   Bars with realistic fills and $1.90: +3.33 points a trade to 15 Dec 2025 (picked there from 720 exits), +6.65 in the next year, 93 % / 92 % wins, winners average 14 / 23 points. Better than all 120 random-minute versions that trade with the move (-2.88).
   Ticks, 16 Dec 2025 - 11 Dec 2026: +7.95 / +7.59 / +6.12 points a trade at 0.05 / 0.25 / 1 s delay (t 2.0-2.7), both halves positive. Unlike the 3-point target it does not depend on the fill. Stops 60-300 all positive on ticks.
   AGAINST IT: 2018 - Oct 2023 loses 1.55 a trade (2018, 2019, 2020 and 2023 negative; 2021, 2022, 2024-2026 positive). About 9 % losers of ~150 points = 4 a month.
   Accounts, 38 months, MFFU Rapid 150K: 2 MNQ 2 accounts $7,510 net; 4 MNQ 9 accounts, 35 payouts, $27,368; 10 MNQ 49 accounts, 66 payouts, $63,177. At 10 MNQ $4,231 a month before accounts, his claimed money, but not his burn rate.
   It is NOT shown to be his exit: his charts show the exit inside the entry candle, a 19-62 point stop on 16 Dec and no losers. On 2-minute candles the same idea wins 22 of his 24 charted trades, 62 % out in the entry candle.
   315 candle exits against his day dollars: none has every calendar day in profit, and the MFFU-days fit is no better than shuffled dollars (40 %+). Exiting at the close of the entry or next candle regardless of profit wins only 38-44 %.
0k. **That version on real ticks (streak/new_bar_ticks.py, new_bar_ticks2.py; 16 Dec 2025 - 27 Nov 2026, 223 trades, $1.90 a micro).** The filter was fitted on bars that include this year, so this tests the FILL, not the filter.
   Target 3 points from the fill, stop 150: 0 losers with an instant fill, 4 / 3 / 3 with 0.05 / 0.25 / 1 s delay, and then -0.76 / -0.06 / -0.02 points a trade. Random filters of the same size do as well in 59-72 % there.
   Target at a fixed PRICE (level + 3; a fill already past it closes at once): 1 big loser at 0.05-1 s, 0 at 0-0.02 s, +0.40 to +1.12 points a trade at all six delays = $220-615 a month at 14 MNQ.
   The price: 42-93 of the 223 trades close at a small loss (about 1 point), so it is not "100 % wins". Not significant (about +0.4 points against a spread of ~10). Targets 4-8 turn negative or zero at some delay.
   On 12 days near contract rolls or holidays the tick level differs from the bar level by more than 5 points; the filter there comes from the bars.
0j. **Closest version to the NEW bot so far (streak/new_bar*.py, 24 Dec 2026).** Aim: ~762 trades, 0 losers, ~$143,000 in 38 months.
   Closest: his two entries, +3 / stop 150, no adds, only when price already moved >= 0.159 of the 20-day average range toward the level in the hour before entry, and yesterday did not close hard against the trade
   (signed open-to-close >= -0.694 of that range). 693 trades (19 a month), 2 losers with realistic fills (1 Apr 2024, 28 Jul 2025), 0 when filled at the level. 14 MNQ on MFFU Rapid 150K: 2 accounts, 1 burned, 36 payouts, $16,196 net.
   THIS IS A HINDSIGHT FIT on all 38 months: on 2018 - Oct 2023 it has 40 losers in 1,341 trades and loses 2.79 points a trade.
   Chosen honestly (to 15 Dec 2025, 208 exits x 9,792 filters) the top 20 have a median of 9 losers and -$356 a month in the next year; shuffled measures do the same.
   0 losers on paper proves little: with fills at the level and a fit on all months, meaningless (shuffled) filters also reach 0 losers in 2 of 5 runs and 1 in the other 3.
   This corrects the older line "no combination of up to 3 of 85 conditions leaves ~762 trades with 0 losers": with other stops and measures it is possible.
   Money: $143,000 from 762 trades at +3 needs ~46 MNQ (his cents gave 45); a 150-point stop at that size would cost ~$13,800, three times the 150K account's room.
0i. **The 16 Dec loser looks like his winners, and the new version is not visible in his stories (his_loser.py, his_loser.txt, 24 Dec 2026).**
   19 measures taken before entry (age of the level, width, approach speed, trend, distance from open / previous day, volume, volatility): the loser is inside the range of his 24 winners on all 19.
   38 months of bars to 11 Nov 2026, +3 / -60: 1,788 trades (he says 1,777) but 39 losers (he says 22; gap_fit.py counts 55 over its own period and fill rules).
   A single cut that leaves 43 % of the trades keeps 11 losers, shuffled losers do as well in 71 %; pairs of cuts keep 8, shuffled 47 %. Chosen on the first half, the cut fails on the second (11, luck gives 9.3).
   If the live bot kept 43 % of the signals (762 of 1,777), taking 24 of 25 has a chance of 2 in 100 million. So the charts to 2 Dec show the OLD version.
   NEXT EVIDENCE NEEDED: charts of days on which the new version ran. The signals it skips are what identifies the filter; about 10 days hold ~20 signals.
0h. **Risk read from the account, and no visible filter (24 Dec 2026).**
   Risk (his_risk.py, his_stop_year.py): his five normal MFFU days average $328; the $3,515 loss is 10.7 of them, matching his "10 days back". At two trades a day that is about $164 a trade, so break-even needs 95.5 % wins.
   At 45 MNQ the loss is about 39 points (inside the 19-62 the 16 Dec bars allow). The size on 16 Dec is assumed, not known.
   Without assuming equal sizes, his cents need at least 45 MNQ closed on 1 and 2 Dec, so at most 2.7 and 3.3 net points a contract on those days (published fees assumed). 24 and 30 Nov allow more (8.7; 57).
   150K limits, third-party pages only: TPT 15 minis / 150 micros, $4,500 drawdown. TPT's own page did not show the numbers.
   Partial exits (his_split.py, 8,360 rules): best fit is as good on shuffled dollars in 10-21 %, so not shown.
   Tick year, 50 ms fills, 35 target x stop pairs (his_stop_year.py): none reaches t = 1; target 3 / stop 40 loses 0.80 points a trade.
   **Filter (his_taken.py): on the 12 charted days, 24 of 25 signals were taken.** The one missing is 16 Nov 10:05 short. So the bot live until 2 Dec shows no filter, and about 2 trades a day does not fit "762 trades in 3 years".
0g. **Size and target read from the cents (his_size.md, 24 Dec 2026).** MFFU's own page (24 Aug 2026) lists MNQ $1.90 and NQ $4.68 a round trip. MNQ alone cannot give his cents, minis + micros can.
   Assuming the same size on each trade of a day: 45 MNQ (4 NQ + 5 MNQ) on 23, 24 and 25 Nov (random cents share one size there in 0.2 %), 53 or 58 on 30 Nov, 25 on 1 and 2 Dec. 94 / 99 and 74 / 79 also solve the cents and mean fewer points.
   Points then come out without a free size: 3.6-6.5 a day for two trades. On ticks a +3 target closed at market fits (miss 0.4 points a day), +4 misses by 1.4, +6 by 5.0, +10 by 14. Weak side: random cents fit one rule as well in 13 %.
   **23 Nov is not a bigger target:** the MFFU evaluation made $3,647.78 while his calendar account made $649.50 the same day. They are two accounts (balances $64.70 apart before that day); price jumped 25.5 points within 10 ms of the touch.
   Profile search (streak/his_profile.py): both entries, 22+ trades a month, 2,443 versions with realistic fills, the best 100 on accounts. 13 needed at most 2 accounts in the choosing period; none of them made money in the next year.
   One loser in two live months is what the touch-fill rebuild gives (8 of 575 on ticks) and unlikely with a late fill on bars (26 of 554). So the open question is the FILL, not the entry. A forward test that logs fills would settle it.
1. **The entry is solved: 27 of his 28 charted trades.** Stop orders AT the high and low (a touch is enough), each side once.
   BOT 1: range 00:00-06:00 New York, until 10:00. BOT 2: range 09:00-10:05, until 13:00. All three trades of 16 Dec fit.
   (Not explained: 18 Nov 12:30 long. Extra signal: 16 Nov 10:05 short.)
2. **His published history looks cleaner than what these rules can produce.** With the live stop (+3 / -60 points) the rebuilt bot has 55 losers in
   38 months, not 22, and 25 from 25 July 2025 to 15 Dec 2026, not 0. News days, range width and 1H structure do not close the gap, alone or
   together (gap_fit.md). His own figures disagree too: $146,000 from 1,777 trades, with a loser the size of 16 Dec, needs ~46 losers, not 22
   (if the size was the same in both versions). ADDS were tested too (adds_model.md): equal-size adds do cut the losers to ~26, but each loser then costs
   50-70 winners and the $146,000 shrinks to -$8,000..+$25,000. None of 385 cells gives 16 Dec, 15-30 losers and $100-200k together.
   A search of 22.4 billion combinations (big_search.md) found none that meets both published sets, and fake targets fit as well as his do (50-62 % of them).
   Not proof: an unknown condition, or a stop that differs between trades, is still possible.
3. **The new version's 100 % is not explained, and should not be trusted live.** CORRECTION: the exact "762 winners, 0 losers" (1H structure + stop to
   entry after +1) was a coincidence. With the touch entry the same rule gives 720-827 winners and 2-10 losers, and the 1H filter removes no more
   losers than chance at the live stop. What stands: any break-even rule tested on bars looks far better than on ticks (75 % against 40 % wins).
4. **The live stop is 19-62 points** (16 Dec), not 200-400.
5. **Size: 31 MNQ with a 60-point stop risks ~$3,700 a trade.** That fits a 150K account with a $4,500 loss limit (one stop, not two), not a 25K.
   With a $1,000 limit (assumed for a 25K, check the plan) 8 MNQ survive one stop and 4 survive two; a +3 winner then pays ~$37 or ~$19 after fees.
   One loser costs ~26 winners; break-even needs 96.3 % wins.
   | account | room | most MNQ at a 60-point stop | after one stop |
   |---|---|---|---|
   | 150K, $4,500 limit | $4,500 | 37 | 31 MNQ leave ~$740 |
   | Rotem: Apex 25K, Intraday Trail | $1,000, and it trails open profit too | 8, only with the full $1,000 of room | ~$30 left: the account is all but gone |
6. Every earlier section that uses a stop of 200-400 points, or calls 16 Dec unexplained, is superseded by 16 Dec / touch_fit.md / gap_fit.md.

Scope: ONLY what the author himself published (public Instagram stories + his lessons), read 3 Dec 2026 onward.
Nothing here is verified. A story highlight is a curated sample. Our own reverse-engineering results are kept apart
(see the last section) and are not part of the claims below.

## The product (his claims)
- Name on his alerts: "BOT NY" and "BOT NY 1" (TradingView), firing 17:00 and 17:05 Israel = 10:00 and 10:05 New York.
- Market: NQ / MNQ (TradingView "E-mini 100 NQ1!"), charts 1 / 2 / 5 minutes.
- "100 % automatic": the bot sends the orders.
- Session: New York morning; trades on his charts mostly 15:00-19:00 Israel = 08:00-12:00 New York.
- Frequency: usually 2 trades a day (often 1 long + 1 short), sometimes 3. Small targets ("small bites every day").
- Method he names: ICT, FVGs, MMXM, top-down bias (monthly -> daily -> 4H -> 1H), SMT with S&P (his lessons 1-2).
- Price of the bot / course / signals: UNKNOWN (not in any material we have).

## Accounts he showed
- 150K evaluation: started 21.10.26; story "profit so far 5,609, target 9,000" (Net Liq 155,609).
  Then one trade +3,647.78 on a vertical 1-min candle (Mon 23.11.26, ~08:56-09:00 NY) -> Net Liq 160,675.98 = passed.
- Live (funded) accounts at MFFU, TPT and Lucid - 3 live accounts in his latest story.

## Results he showed
November 2026 trading calendar (one account, presumably the 150K evaluation), 19 days, ~ +$7,557, 0 red days:

| date | P&L $ | date | P&L $ |
|---|---|---|---|
| 02.11 | 167.50 (win% shown 88 %) | 16.11 | 246.00 |
| 03.11 | 184.50 | 17.11 | 124.50 |
| 04.11 | 113.00 | 18.11 | 394.00 (3/3, Net Liq 156,127.50) |
| 05.11 | 469.00 | 19.11 | 196.00 |
| 06.11 | 63.00 | 20.11 | 640.00 (3/3, Net Liq 156,963.50) |
| 09.11 | 1,096.50 | 23.11 | 649.50 |
| 10.11 | 432.50 | 24.11 | 292.50 |
| 11.11 | 734.50 | 25.11 | 312.50 |
| 12.11 | 570.50 | 30.11 | 342.50 |
| 13.11 | 529.00 | 26-27.11 | holiday |

Other days:
- Live MFFU: +525.56 (Tue, 2 shorts), +290.56 (Wed, 1L 1S), +336.30 (Mon, 1L 1S), +217.78 (Tue, 2 longs).
- Latest story (a Wednesday): +224.50 / +267.78 / +271.50 on three accounts, 1L 1S, alerts 17:00 and 17:05 Israel.
- Streak: no losing trade 12 Nov - 15 Dec 2026; a LOSING DAY on 16 Dec 2026.

## New version announced (story, 23 Dec 2026; his claims)
- "NQ SYSTEM", new version of both bots; existing customers first, then the wide public. Price still not given.
- Two months live: realised profit above $17K, of which $5,020 withdrawn, and one loss.
- About three years of backtest + two months live, one account, old -> new version: trades 1,777 -> 762; wins 98.76 % -> 100 %;
  losers 22 -> 0; profit ~$146,000 -> ~$143,000; ~$4,000 a month. Also: better order handling, automatic news / holiday calendar.
- Not given: drawdown, stop, contracts, number of accounts behind the $17K, how much of the new version's record is live.

## Raw material in this folder
- GROUND_TRUTH.md - every story read, with the chart notes (times in Israel; NY = Israel - 7 after 1 Nov).
- trades_fixed.csv - 21 trades read off his story charts (date, side, entry minute, price, timeframe, arrows), with fixes.
- trades_seen.csv / trades_user.csv - earlier readings.
- nov_full_1m.csv, recent_all_1m.csv (+ _ES), seconds_1s.csv - our NQ / ES data for those days.

## Still unknown / wanted
- His price and what exactly is sold (bot access, signals, course).
- Zoomed charts for each trade (exact arrow minutes and prices); his YouTube lessons beyond 1-2.
- Any month other than Nov-Dec 2026; his drawdown; how many accounts lost.

## Our research (separate, NOT his claims) - pointers only
- GROUND_TRUTH.md sections "Scale-in", "FINGERPRINT", "Exits from 1-second bars": what the arrows suggest
  (entries on the breakout minute; small target / far stop or averaging-in).
- ../pipe/out/eliav_match.md and ../pipe/README.md (12 and 17 Dec 2026): clones over 2018-2026 - a month like his is
  common for any small-target / far-stop bot; no clone with a lasting edge found.
- v2_claim.py + v2_claim_results_1..4.txt (23 Dec 2026), the new version's numbers:
  - Arithmetic: the 1,015 removed trades (993 winners + 22 losers) were worth only ~$3,000 together. If the removed winners
    averaged the same $188 as the kept ones, the average loser was ~$8,300 (44 wins); at half that, ~$4,100 (22 wins).
  - Filter placebo (no-edge trades, best AND of up to 4 filters keeping 35-50 %): with +2 pt targets / 600 pt stop, which start at
    the same 22 losers, 55 % of the bots reach 0 losers in the chosen period; all still lose on average on unseen years.
    With +5..+15 pt targets (closer to his) they start at 52+ losers and none reaches 0. Averaging-in was not tested.
    So 0 losers after filtering proves nothing by itself, but this does not show that his record is luck either.
- two_bots.py / two_bots_hist.py (23 Dec 2026): are the 21 trades TWO rules ("BOT NY" + "BOT NY 1")? 1.15 M rules, all in pairs.
  - Best pair hits 8/21 at <= 3 a day (best single rule 5/21). It beats 200 fake lists at random times (0 % reach it, hold-out too).
  - Against fakes placed on OTHER fresh 30-min breaks of the same day and side it does not: 94 % of fakes do as well or better,
    hold-out p 6.5 %. So the search again found "he enters near breaks", not which break.
  - 38 months: the five best pairs win 91-93 % at +10/-120 (random days about the same) and 95.7-96.3 % at +10/-600,
    not 98.76 %; no average result is clearly positive, and none gives his three trades of 16 Dec.
  - Reading: if his rule were in this library, one pair should hit nearly all 21. So the rule uses something not in the library,
    or the read minutes / prices are off. More combinations of the same features will not settle it; exact trades will.

## Original story screenshots (added 23 Dec 2026)
`stories/` = the 15 images the user sent on 2 Dec 2026 (the source of GROUND_TRUTH.md and trades_fixed.csv), at the
resolution they were sent (phone screen captures of Instagram stories, ~550x970). story_118 = his profile page,
story_119 = his text post, 120-132 = the chart / P&L stories (3/3 days, 150K evaluation, MFFU live, the November
calendar in 131, three Lucid accounts in 132). No higher-resolution copies exist in this project.

## THE ENTRY RULE (23 Dec 2026, from the pixel-exact bars) - read this first
- read_stories.py registers every story chart on our 1-minute data. His arrows float a few pixels OUTSIDE the bar, so the prices in
  trades_fixed.csv were wrong, and so were several minutes; four trades were missing and one had the wrong side.
  **trades_exact.csv (25 trades) replaces trades_fixed.csv.** Entry and exit are inside the same bar in all 25.
- **BOT 1**: high / low of 00:00-06:00 New York; trade the first break of each side until 10:00. 14/14 of his trades, 14 signals, 0 extra.
  (Range starts 23:15-00:30 fit equally well; the 06:00 end is exact.)
- **BOT 2**: high / low of 09:00-10:05 New York (start 08:50-09:00 ties); first break until 13:00. 10/11 of his trades, 1 extra signal.
  10:05 New York = 17:05 Israel = the time of his "BOT NY" alert; the grid found it without using the alert.
  Not explained: his 18 Nov 12:30 long; extra: 16 Nov 10:05 short.
- Control (range_verify.md A): the same grids on 300 fake lists never score above -2; real 14.0 and 9.5.
- Exit is NOT pinned down: a small target (some of his bars leave only 3.5-5 points past the level) and a far stop.
  +5 with a stop of 80+ gives no loser 12 Nov - 15 Dec, as he showed.
- Does not fit: 16 Dec. The rules give 07:32 long, 09:52 short, 11:02 short, all winners at +5; his by-eye reads are 06:10 short, 07:25 long and a
  losing 10:45 long. There is no screenshot of that day. -> UPDATE: there is - see 'The 16.12 loss story' below.
- History: range_hist.md. Rules, code: h4_break.py, range_bots.py, range_verify.py, range_hist.py.
- Older sections here and in GROUND_TRUTH / LOOP_STATE that rest on trades_fixed.csv are superseded.

## EXIT AND NEW-VERSION FILTER (23 Dec 2026, exit_fit.py / exit_fit.md) - narrowed, not solved
- Money test, free of contract size: 22 losers AND net profit = ~778 average wins ($146k / $188). Of 560 exits the best are a target of
  about 4 points (at NQ 27,000) or 2-3 % of the range, with a stop of ~200-300 points or 1-2 ranges: 20-24 losers, net 791-939 wins,
  average loser 39-51 wins (~$7,300-9,600). $188 a win = ~2.2-3.3 NQ (22-33 MNQ). These exits are near-equal; none is proven.
  5/220 fixed: 29 losers, net 1,008. 10/440 fixed: 78 losers, rejected. 5/400 scaled: 23 losers but net 977, a worse money fit.
- If he changed the size in the new version, the $188 step fails and only the number of losers (22) still constrains the exit.
- His November day P&L is not number of trades x a constant (rank corr +0.26). It follows the 5-day average range best (+0.65, p 0.009,
  best of 5 tried): the target or the size may scale with volatility. A lead only (15 days).
- Filter: no combination of up to 3 of 85 conditions leaves ~762 trades with 0 losers. Best lead: 1H structure (last MSS) agrees with the
  trade - 1,041 of 1,874 trades and only 4-7 of the 20-24 losers. With early entries only: 730 trades, 1 loser (chosen afterwards).
  Only bot 1, only bot 2, first of the day, no 3-trade days: 9-15 losers left, rejected.
- 16 Dec: none of the 560 exits makes any of the three signals lose; each ran 20+ points with at most 12 against. So the exit cannot explain
  that day: his live trade was another trade (entry rule or data differ), or the by-eye reading / date is wrong. A trade record is needed.
- 12 Nov - 15 Dec: the best exit (+4 scaled / stop 300 scaled) has one loser, on 26 Nov - a US holiday his bots did not trade. On the days
  he traded it has none, as he showed. (The "losers 12.11-15.12" column of exit_fit.md counts that holiday.)

## CENTS, TARGET MODEL, MANAGEMENT (23 Dec 2026: cents.py, manage_fit.py, be_ticks.py and their .md files)
- Cents: the five results with cents after 23 Nov are one MFFU account (the balances add up exactly). Fees mod $0.50 are 44, 44, 20, 22, 22
  cents, so with MNQ only and one fee the total contracts were NOT the same every day. The number itself cannot be solved: 224 of 281 possible
  fees fit, contracts repeat every 25, and random cents fit one fee + one target as well as his do. MFFU's real MNQ fee would narrow it.
- November calendar (15 days, one free number per model): A fixed target and size R2 -0.08; B k x range R2 -0.08, so B does NOT win.
  k x 5-day average range R2 +0.27 (leave-one-out +0.16, p 0.022; without 9 Nov +0.44, p 0.003). Best of 7 models, weak evidence.
  With the cents this points to contracts (or target) that follow recent daily volatility, not the range being broken.
- Management on 1-minute bars: 1H structure + stop to entry after +1 point (+4 / stop 300) = 1,041 trades, 0 losers, 279 at entry, so
  **762 winners**, net 92 % of v1 (superseded: a coincidence, see conclusion 3). The number equals his 762, but it is one cell of ~300 tried and assumes he does not count trades closed at entry.
- On real ticks (Dec 2025 - Dec 2026, 336 trades with 1H structure) that rule does not behave so: wins 40 % instead of 75 %, 202 instead of 84
  closed at entry or slightly below, half the points. 1-minute bars hide the return to entry inside the minute. If his new version was built
  on a bar backtest, its 0 losers may be this same artefact. No management: 99 % wins on ticks as well, 2 losers of ~330 points each.
- Before commission the v1 bot made +646 points in 575 trades on ticks = 1.1 points a trade; at $1.34 a round trip MNQ (0.67 points) little is left.
## The 16.12 loss story (story_267_loss_wed_1612.png, sent by the user 16-17 Dec 2026)
- NQ1! 2-minute chart, "Wednesday", account panel: Total P/L -3,515.18, Net Liq 1,506.16 (the account is still ~+1,500).
- His text (summary): a significant loss for the bots, "takes me 10 days of profit"; "by the historical checks, since July 25 (July 2025)
  the bot had not lost until today" (incl. his 2 months live); MFFU withdrawals over 16K; everything under control.
- Arrows read by eye (Israel time, NY = -7): ~14:00 blue under ~26,230 + red ~26,245; ~15:00 blue ~26,370, ~15:15 red
  ~26,400 (two small wins); ~17:20 a BLUE arrow under ~26,140 (a long after 10:05 NY) with no exit arrow, and the day's
  low ~26,045 at ~18:05, then a rally to 26,600. -> the loss looks like that long, stopped somewhere above ~26,045,
  i.e. a stop of <= ~95 points, and ~$3,900 lost (net of the two wins) -> ~$41 a point = ~2 NQ / ~20 MNQ.
- That long sits at a low after a drop - not a range breakout. To check against the 1-min / 1-s data.
- Key consequence for the exit: price rallied to 26,600 later that day, so a stop of 200-300 points would NOT have been
  hit and that long would have won. A real loss there means a stop of roughly <= 95 points (or a time / manual exit).

## 16 DEC SOLVED + TOUCH ENTRY (23 Dec 2026: read_stories.py story 267, touch_fit.py, stop_ticks.py)
- By pixels the arrows are three sell/buy pairs, not a lone long at 10:20 (that corrects the by-eye reading above):
  06:02-06:03 sell, bought back 06:08-06:09 | 07:32 long, out in the same bar | 11:02 short, out in the same bar.
- The 00:00-06:00 low was 26,209.75 and the 06:03 low was 26,209.75: a touch, no break. That is why the '>' version missed it; it also uses up the
  short side, so the 09:52 short disappears. Price then rose to 26,272 -> this short is the loser, stop between 19 and 62 points.
  It is also the only trade whose exit is in a later bar.
- Dollars: +3 points for $188 = 31 MNQ; one 60-point loss less two wins and $1.34 fees = -$3,510; he showed -$3,515.18. Suggestive only: size, target,
  stop and fee are all free here, and +4 would need an 81-point stop, which the chart rules out.
- 1H structure disagrees with that short: the filter we suspect in the new version would have skipped it (and the winning 11:02 short).
- Real ticks, Dec 2025 - Dec 2026, 575 trades, filled at the touching trade: +3 / stop 60: 8 losers, +2.16 points a trade before cost;
  with 1H structure 336 trades, 2 losers, +2.66. +4 / stop 60: 14 and 5 losers, +2.47 and +3.07. Stop 95: +4 has 9 and 3.
  Caution: one year, and a real stop order fills later than the touching trade, so the entry is optimistic.
- Break-even with offset on ticks (+4 / stop 60, moved after +1): offset 0: 96 of 575 below zero; +1 tick: 51; +2 ticks: 36. After $1.34 a round trip
  340-377 of 575 are not positive. Every break-even version earns less than none.
- NQ + MNQ mixes: with Topstep's fees 21-24 of 548 mixes fit each day, so the cents still do not give the size. A constant mix would also leave a
  constant remainder, so size or mix changed between days either way.

## THE LOSER GAP (23 Dec 2026: gap_fit.py, gap_fit.md) - 38 months, 1-minute bars, touch entry, +3 / -60 fixed before looking, stop first in a bar
- News (official BLS / Census / Fed dates; ISM by rule): days of CPI hold 9 of 55 losers in 5 % of the trades (p 0.001, the only release that stands out).
  No entry within 15 min of a release and nothing open through it: 11 losers go with 126 trades (p 0.001), 44 stay, 23 of them since July 2025.
  Skipping all release days: 592 trades and 20 losers go, 35 stay - what random removal does (p 0.26).
  His live bot did not skip release days: it traded NFP 6 Nov, CPI 10 Nov, PPI 13 Nov, retail sales 17 Nov and 16 Dec. None of the 25 trades in
  trades_exact.csv is within 15 minutes of a release, so that narrower filter is possible. The new version does announce a news calendar.
- Range width in fifths, narrow to wide: 16/15/9/6/9 losers (p 0.15). Narrow ranges lean worse, but the fifths that were worst in the first half
  leave 15 of 28 losers in the second half, random 17. No filter there.
- 1H structure: 1,043 trades, 29 losers, 11 since July 2025 (p 0.38, no better than chance). The p 0.0004-0.037 found earlier was at 200-300 point
  stops. It would also have skipped the 16 Dec loser, so it cannot leave "only 16 Dec".
- 1H + no release days: 729 trades, 21 losers, exactly what random removal leaves.
- Old version, room for a hidden filter: 1,876 rebuilt trades against his 1,777. Dropping ~99 trades would have to catch 33 of the 55 losers.
- Bar order does not explain it: target always first, in bars of 1-15 minutes, still leaves 41-43 losers. The worst case for the entry bar gives 115.
- 0 losers in 814 trades at the rebuilt bot's own loss rate: about 3 in 100 billion. Not luck.

## ADDS / SCALE-IN TESTED (23 Dec 2026: adds_seen.py, adds_model.py and their .md files)
- Pixels: entry arrows with more than one head on 5 charted trades - 20 Nov 16:56 (2), 23 Nov 15:55 (2), 24 Nov 13:14 (2), 25 Nov 13:24 (3),
  1 Dec 13:00 (2; times Israel). All heads sit on the SAME bar, stacked, so there is no distance or delay to read; an arrow is not drawn at its fill price.
- EXIT arrows are multi-headed just as often: 16 Nov, 17 Nov, 18 Nov, 20 Nov 14:04 (3), 23 Nov; 16 Dec 06:03 probably (blurred).
- Ticks: before +4 was reached, price had gone against the five multi-head entries by 0, 0, 1.5, 7.5 and 14.5 points. Single-head entries went through
  8, 8, 12.25 and (if the target was +4) 28 points against. No add distance X fits both. The likely reading is one order filled in parts, which
  shows on exits as well. An add at 13-14 points on 1 Dec alone cannot be excluded.
- Model: one unit at the touch, an equal unit at X (and 2X) against, all out at average + 2..5, stop 30-95 from the first entry; 360 cells + 25 without
  adds. Same target and stop: fewer losers in all 280 cells with a stop up to 60 (median -12), but fewer points in 38 months in all of them.
  Best with 16 Dec right: X 10, 2 adds, +2 / stop 60: 26 losers, 10 since July 2025, one loser = 68 winners, $900 in 38 months at the 16 Dec size.
  Cells with 16 Dec and $100-200k have 69 or more losers. Fewest losers since July 2025 with 16 Dec right: 9, he says 0.
- Ticks, one year: adds earn more in 74 % of the cells and have as few as 1 loser. The 38 months show what that year hides.
- November day P&L: no cell correlates (best +0.28, chance level for one cell 0.51).
- The 19-62 point stop on 16 Dec does not depend on the number of entries: it is how far price was from the FIRST entry in the exit bar.
- The changing cents still say that size (or the NQ / MNQ mix) changes between days; adds are not needed for that.

## BIG SEARCH FOR BOTH SETS (24 Dec 2026: big_base.py, big_search.py, big_ticks.py, gap_dates.py, .md files, big_best.csv)
- Mandatory first: 27 of 28 charted trades and all three 16 Dec entries. 3.6 million window pairs -> 10,368 left. All of them enter on the TOUCH (1, 2 or 4 ticks
  through reach 26 at most) and end the night range exactly at 06:00. Not pinned: start 23:10-00:25, bot 2 range 08:50-09:15 to 10:01-10:09,
  trading until 10:00 or later (bot 1) and 12:30 or later (bot 2).
- Then 540 representative window pairs x 2,184 exits x 19,008 filters = 22.4 billion nominal; 8.8 million old-version candidates pass the mandatory part
  (which rules out every direction filter and more). The new version was searched around the best old ones only, so a joint fit elsewhere could be missed.
- Old version: 124,213 candidates have the right trades and losers, 20,365 also the money at the 16 Dec size - so matching those numbers identifies nothing.
  With 0 losers from 25 July 2025 to 15 Dec 2026 as well: none. The fewest is 2.
- New version: the fewest losers at ~762 trades is 1 in the 120 best families, never 0. Both sets together: no pass.
- Closest: +1 % of the range / -40, stop to +0.5 after +1, no CPI / NFP days: 1,739 trades, 25 losers, 12 of them in his no-loss period, 16 Dec -$3,744.
  New: 1H structure, no CPI, no holidays, no narrow ranges, doubling at -10: 791 trades, 2 losers, 93 % of the old profit.
- Placebo, same search: 16 targets with fake numbers (50 % fit as well or better), 16 with fake dates (62 %). The fit is no evidence for Eliav's bot.
- Ticks, one year, $1.34 a round trip: old +$0.45 a trade (+-0.55, not different from zero), 56.6 % of trades positive after the fee against 98.6 % on bars.
  New +$2.99 per first MNQ (+-1.58), 264 of 265 positive, the one loser 100 points; its filters were picked for few losers, so do not trust it forward.
- final_table.md: the plain rules over 38 months after the fee: +3/-60 $1.62 a trade, +4/-60 $2.53, with 1H structure $2.01 and $3.08.
