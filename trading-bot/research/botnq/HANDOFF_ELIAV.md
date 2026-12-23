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

## Original story screenshots (added 23 Dec 2026)
`stories/` = the 15 images the user sent on 2 Dec 2026 (the source of GROUND_TRUTH.md and trades_fixed.csv), at the
resolution they were sent (phone screen captures of Instagram stories, ~550x970). story_118 = his profile page,
story_119 = his text post, 120-132 = the chart / P&L stories (3/3 days, 150K evaluation, MFFU live, the November
calendar in 131, three Lucid accounts in 132). No higher-resolution copies exist in this project.

## The 16.12 loss story (story_267_loss_wed_1612.png, sent by the user 16-17 Dec 2026)
- NQ1! 2-minute chart, "Wednesday", account panel: Total P/L -3,515.18, Net Liq 1,506.16 (the account is still ~+1,500).
- His text (summary): a significant loss for the bots, "takes me 10 days of profit"; in the backtests of the last 25
  months the bot never lost until today (incl. 2 months live); MFFU withdrawals over 16K; everything under control.
- Arrows read by eye (Israel time, NY = -7): ~14:00 blue under ~26,230 + red ~26,245; ~15:00 blue ~26,370, ~15:15 red
  ~26,400 (two small wins); ~17:20 a BLUE arrow under ~26,140 (a long after 10:05 NY) with no exit arrow, and the day's
  low ~26,045 at ~18:05, then a rally to 26,600. -> the loss looks like that long, stopped somewhere above ~26,045,
  i.e. a stop of <= ~95 points, and ~$3,900 lost (net of the two wins) -> ~$41 a point = ~2 NQ / ~20 MNQ.
- That long sits at a low after a drop - not a range breakout. To check against the 1-min / 1-s data.
