# Handoff: Eliav's "BOT NQ" - what he shows and sells (as of 23 Dec 2026)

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
