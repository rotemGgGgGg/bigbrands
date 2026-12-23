# BOT NQ - reverse-engineering target (from the author's public Instagram stories, read 2026-12-03)

Everything here is what the author SHOWED. It is not verified: a public highlight is a curated sample.

## What the stories say
- NQ / MNQ, charts on 1-2-5 min (TradingView, "E-mini 100 NQ1!"). "100% automatic", orders sent by the bot.
- 2 trades a day is typical (often 1 long + 1 short), sometimes 3. Small targets ("small bites every day").
- Two TradingView alerts named "BOT NY" and "BOT NY 1" fired at 17:00 and 17:05 Israel time
  = 10:00 and 10:05 New York (Israel UTC+2, New York UTC-5 after 1 Nov). -> a New York session bot.
- Trades on the charts mostly between ~15:00 and ~19:00 Israel = 08:00-12:00 New York.
- Author trades ICT, many FVGs (per the user).
- Accounts: a 150K evaluation (passed), live accounts at MFFU, TPT, Lucid (3 live as of the latest story).

## Daily P&L, November 2026 (the author's trading calendar; one account, presumably the 150K evaluation)
| date | weekday | P&L $ | note |
|---|---|---|---|
| 2026-11-02 | Mon | 167.50 | win% shown 88% (not 100%) - check |
| 2026-11-03 | Tue | 184.50 | |
| 2026-11-04 | Wed | 113.00 | |
| 2026-11-05 | Thu | 469.00 | |
| 2026-11-06 | Fri | 63.00 | |
| 2026-11-09 | Mon | 1,096.50 | |
| 2026-11-10 | Tue | 432.50 | |
| 2026-11-11 | Wed | 734.50 | |
| 2026-11-12 | Thu | 570.50 | |
| 2026-11-13 | Fri | 529.00 | |
| 2026-11-16 | Mon | 246.00 | story: 3/3 wins? (Total P/L 246.00 on the 150K screenshot) |
| 2026-11-17 | Tue | 124.50 | |
| 2026-11-18 | Wed | 394.00 | story: 3/3, 2 short 1 long, Net Liq 156,127.50 |
| 2026-11-19 | Thu | 196.00 | |
| 2026-11-20 | Fri | 640.00 | story: 3/3, 1 long 2 short, Net Liq 156,963.50 |
| 2026-11-23 | Mon | 649.50 | |
| 2026-11-24 | Tue | 292.50 | |
| 2026-11-25 | Wed | 312.50 | |
| 2026-11-26/27 | | - | US holiday, no trading |
| 2026-11-30 | Mon | 342.50 | |
Sum ~ $7,557 in 19 days, 0 red days.

## Other days shown (account / date to be confirmed)
- 150K: Total P/L 246.00 -> Net Liq 155,609 (story "challenge started 21.10.26, profit so far 5,609, target 9,000").
- 150K: +3,647.78 in one trade on a vertical 1-min candle near 15:56-16:00 Israel (= 08:56-09:00 NY); Net Liq 160,675.98 -> passed.
- Live MFFU: +525.56 (Tue, 2 shorts), +290.56 (Wed, 1L 1S), +336.30 (Mon, 1L 1S), +217.78 (Tue, 2 longs).
- Latest (Wed): +224.50 / +267.78 / +271.50 on three accounts, 1L 1S, alerts 17:00 and 17:05 Israel.

## Still needed from the user
- Each day's chart zoomed so the arrow minutes and prices can be read.
- Links to the author's YouTube videos that explain the method.

## Stories matched to dates (by Net Liq / Total P&L and by price on the chart vs our 1-minute data)
| story | date | what the chart shows (Israel time; NY = Israel - 7) |
|---|---|---|
| "1 trade, win", Total P/L 246 | Mon 2026-11-16 | red arrow over ~27,700 then blue under ~27,650 around 15:00-15:20 (day high 27,710.75 at 15:16) |
| "2/2, 1 long 1 short" | Tue 2026-11-17 | blue under ~27,370 then red at the high ~27,430 (day high 27,432.25 at 15:07 = 08:07 NY); later red ~27,300 near 16:30 then lower |
| "3/3, 2 short 1 long", Total 394 | Wed 2026-11-18 | |
| "2/2, 1 long 1 short", last 26,799 | Thu 2026-11-19 | |
| "3/3, 1 long 2 short", Total 640 | Fri 2026-11-20 | red arrow AT the high 26,504.25 = 17:00 Israel = 10:00 NY (same minute as the "BOT NY" alert) |
| +3,647.78, vertical 1-min candle 15:56-16:00 | Mon 2026-11-23 | 25,925 -> 26,648 in minutes (our data agrees) |
Arrow pairs look like entry + exit: long = blue below then red above, short = red above then blue below. To confirm.

## MMXM detector (mmxm.py, first draft) vs the matched days
- 2026-11-20: it finds the sweep AT 17:00 Israel (the 26,504 high) and an MSS at 17:15 - the same place the author's red arrow sits.
  But his arrow is at the high itself, before any MSS -> either the arrows mark something else, or the bot enters earlier.
- Other days: no clean match yet. Needs the exact arrow minutes (zoomed screenshots).

## Lesson 2 (bias, top-down) - what it adds
- Bias from the big maps: monthly -> daily -> 4H -> 1H. A finished buy model + SMT at the high (NQ makes the high,
  S&P does not = "divergence") -> sell bias until the monthly gap below is reached. Trades only with the bias.
- Timeframe alignment: 4H gap -> trade 15m; 1H gap -> trade 5m. Every later break of structure in the trend is joined
  the same way (MSS -> back to the first gap -> continuation). One asset's sweep / SMT is enough.
- Fits the bot's tape: 8 of 12 trades were shorts during the fall 27,700 -> 25,600 (16-20.11).

## mmxm2.py (strict lesson model: body close beyond the last fractal swing + gap in the leg -> limit at the nearest gap)
32 variants (1/2/3/5 min, fractal 1/2, with/without the prior sweep, near edge / mid): best 1 of 12 trades (18.11 16:30),
p 0.20 vs random twins. The lesson's model, coded literally, does NOT reproduce the bot's entries.
Example why: 16.11 14:06 - his short sits in the first 1m gap of a straight drop; the last swing low broke BEFORE that
gap existed, so there is no fresh MSS at the entry. The bot seems to enter the first gap of a displacement leg, with the
trend, without waiting for a new structure break.

## Scale-in (found 2026-12-03 from the arrows)
CHECKED 2026-12-23 (adds_seen.md): more likely one order filled in parts - the heads share one bar, exits show them as often, and ticks show
no move against the entry before two of the five. The prices and minutes below were read by eye and are superseded.

Several trades show TWO entry arrows of the same colour and ONE exit arrow of the other colour:
- 24.11 13:15 short ~26,282: 26,255 at 13:16, then UP to 26,304 at 13:22 (a second sell = the add), back to 26,256 at 13:22,
  then 26,350 by 13:25. Two sells ~26,282 / ~26,300, one buy ~26,256 -> both in profit.
- 01.12 12:52-13:10 long ~27,306: price dips to 27,304 at 13:07 (the add), then 27,370 at 13:10 -> one exit.
- 25.11 13:22 short: 1 red first, then several arrows (adds?).
If the bot adds when price goes against the first entry and exits everything on the bounce, that explains the
100% win rate: wins are small and frequent, and the risk sits in the day the bounce does not come (averaging down).

## FINGERPRINT (2026-12-03): he enters ON the breakout minute of the recent range
21 trades (05:47-12:25 NY). The entry minute itself breaks the prior-30-minute high (long) / low (short):
13 of 21. A random minute of 05:30-12:30 NY on the same days does that on a random side 10.6% of the time ->
binomial p = 2e-8. Prior-60-minute range: 12 of 21 vs 7.5% -> p = 5e-9. Most of the rest broke it 5-13 minutes before.
Exception: 20.11 09:57 short sold the day's high (no break).
Caveat: entry minutes were read from story charts; the arrows sit on moves, so breakout minutes may be over-represented.
Also NOT the trigger: a fresh raid of PDH/PDL, Asia or London high/low in the last 30 min (0 of 21).
16.11 top-down: at 07:06 NY price sat at the top of an open bullish 4H/1H gap (27,203-27,689, from 09.11); the lesson
would look for a LONG there. The bot shorted the break of the 05:00-06:50 range instead (continuation, bearish week).

## Exits from 1-second bars (seconds_1s.csv, 2026-12-03)
From the first second price touched his entry: +10 / +15 / +20 points were reached in 21 of 21 trades within 10 min
(median 47 / 63 / 74 seconds = "out in the same or the next bar"). Adverse move before +20: median 9 points, but
24, 27, 41 and 54 points in four trades -> to keep every trade a winner the stop must sit >= ~55 points away (or he adds).
Shape: target ~10-20, stop ~55+ -> needs a win rate above ~75% just to break even; one stopped day = 3-5 winning days.

## MMXM applied trade by trade (mmxm_diag.py, 2026-12-03)
- 1-minute MSS in his direction before every entry (median 9 min before). Sweep before that MSS: 10 of 21.
- Entry inside the lesson's gap (the retrace after MSS): 1 of 21. The bot does NOT wait for the retrace; it enters on
  the next break in the same direction (= the '2nd break' finding).
- A 1m MSS precedes almost every range break, so it does not tell his breaks from the others (precision 7%).
- Higher-timeframe MSS direction (the lesson-2 bias): last 1H MSS points his way in 10/11 of his breaks vs 55% of the
  others; 15m 73% vs 45%; 4H 73% vs 61%. -> the 1H structure is the bias filter.
